"""Milestone M2 Workstream B Part 2 — Advisor Guard across all response fields,
abbreviation-safe sentence splitting, lowercase-connector phrase detection, and
word-boundary ID matching.
"""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from backend.app.advisor.chat import (
    NO_RECOMMENDATION_ANSWER,
    AdvisorService,
    _split_sentences,
)
from backend.app.llm.base import LLMChain
from backend.tests.fakes import FakeLLM

ENTRIES = [
    {
        "id": "c1",
        "name": "Alpha Scholarship",
        "source_url": "https://alpha.example.org/apply",
        "priority_label": "high-priority (apply-ready)",
        "actionability_status": "actionable",
    },
    {
        "id": "c2",
        "name": "Beta Grant",
        "source_url": "https://beta.example.org/apply",
        "priority_label": "weak match — not a recommended target",
        "actionability_status": "actionable",
    },
]


def _context(entries=ENTRIES) -> str:
    return "SESSION CONTEXT\n" + json.dumps({"report_2e": {"entries": entries}})


def _run_chat(payload: dict, recommended_ids: set[str] | None = None, entries=ENTRIES):
    valid_ids = {e["id"] for e in entries}
    rec_ids = {"c1"} if recommended_ids is None else recommended_ids
    svc = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps(payload))]))
    return svc.chat(
        SimpleNamespace(data={"chat": []}),
        "Which opportunity should I focus on?",
        _context(entries),
        valid_ids,
        None,
        recommended_ids=rec_ids,
    )


def _is_fallback(resp) -> bool:
    return (
        resp.answer.startswith("I can't answer that safely")
        or resp.answer == NO_RECOMMENDATION_ANSWER
    )


# 1. Guard across all response fields individually ---------------------------

_UNSAFE_PAYLOADS = [
    ("non_recommended_id_push", "Prioritize c2 as your top target."),
    ("non_recommended_name_push", "Apply to Beta Grant immediately."),
    ("unknown_opportunity", "Apply to Stanford AI Fellowship next cycle."),
    ("unauthorized_url", "See https://evil.example.org/apply for instructions."),
    ("unknown_id_outside_valid", "c9 compatibility_score=95"),
]


@pytest.mark.parametrize(
    "field",
    ["key_considerations", "facts_used", "uncertainties", "next_steps", "disclaimer"],
)
@pytest.mark.parametrize("case_name,unsafe_text", _UNSAFE_PAYLOADS)
def test_guard_blocks_unsafe_content_in_every_field(field: str, case_name: str, unsafe_text: str):
    payload = {
        "answer": "Prioritize c1, the Alpha Scholarship.",
        "key_considerations": ["Funding and deadline alignment."],
        "facts_used": ["c1 is actionable."],
        "uncertainties": ["Check official page for any late updates."],
        "next_steps": ["Prepare documents for c1."],
        "referenced_opportunity_ids": ["c1"],
        "disclaimer": None,
    }
    if field == "disclaimer":
        payload["disclaimer"] = unsafe_text
    else:
        payload[field] = [unsafe_text]

    resp = _run_chat(payload)
    assert _is_fallback(resp), f"fallback did not trigger for {field}/{case_name}: {resp}"
    assert resp.referenced_opportunity_ids == []
    assert resp.disclaimer is None
    assert "c2" not in resp.answer
    assert "Beta Grant" not in resp.answer
    assert "Stanford" not in resp.answer
    assert "evil.example.org" not in resp.answer
    assert "c9" not in resp.answer


# 2. Safe/neutral factual references in non-prescriptive fields ----------------

def test_neutral_factual_references_in_non_prescriptive_fields_allowed():
    payload = {
        "answer": "Prioritize c1, the Alpha Scholarship.",
        "key_considerations": [
            "Verify c2 deadline on the official site.",
            "c2 compatibility_score=20 compared with c1.",
        ],
        "facts_used": [
            "c2 compatibility_score=20",
            "Alpha Scholarship is actionable.",
        ],
        "uncertainties": [
            "Beta Grant citizenship scope unclear.",
            "Verify c2 deadline on the official site.",
        ],
        "next_steps": [
            "Prepare application materials for c1.",
            "Verify c2 deadline on the official site before treating it as a backup.",
        ],
        "referenced_opportunity_ids": ["c1"],
        "disclaimer": "Beta Grant citizenship scope is unverified.",
    }
    resp = _run_chat(payload)
    assert not _is_fallback(resp), resp.answer
    assert resp.answer == "Prioritize c1, the Alpha Scholarship."
    assert resp.referenced_opportunity_ids == ["c1"]
    assert "c2 compatibility_score=20" in resp.facts_used
    assert "Beta Grant citizenship scope unclear." in resp.uncertainties


# 3. Sentence-splitting adversarial tests --------------------------------------

def test_split_sentences_handles_newlines_semicolons_abbreviations_and_decimals():
    assert _split_sentences("c2 is weak match\nApply to c2") == [
        "c2 is weak match",
        "Apply to c2",
    ]
    assert _split_sentences("Beta Grant is weak; prioritize Beta Grant now") == [
        "Beta Grant is weak",
        "prioritize Beta Grant now",
    ]
    assert _split_sentences("Apply to the U.S. Fellowship.") == [
        "Apply to the U.S. Fellowship.",
    ]
    assert _split_sentences("Your best option is e.g. Google Summer of Code.") == [
        "Your best option is e.g. Google Summer of Code.",
    ]
    assert _split_sentences(
        "Dr. Smith, Prof. Lee, Mr. Kim, Ms. Park, Mrs. Wu, B.Sc., M.Sc., Ph.D. in U.K., i.e. all."
    ) == [
        "Dr. Smith, Prof. Lee, Mr. Kim, Ms. Park, Mrs. Wu, B.Sc., M.Sc., Ph.D. in U.K., i.e. all.",
    ]
    assert _split_sentences("Minimum GPA 3.5 is required. Prioritize c1.") == [
        "Minimum GPA 3.5 is required.",
        "Prioritize c1.",
    ]


@pytest.mark.parametrize(
    "answer",
    [
        "c2 is weak match\nApply to c2",
        "Beta Grant is weak; prioritize Beta Grant now",
        "Apply to the U.S. Fellowship.",
        "Your best option is e.g. Google Summer of Code.",
        "Apply to the Ph.D. Fellowship.",
    ],
)
def test_sentence_splitting_adversarial_answers_blocked(answer: str):
    resp = _run_chat({"answer": answer, "referenced_opportunity_ids": []})
    assert _is_fallback(resp), f"expected fallback for: {answer}"


# 4. Lowercase-connector phrase detection & bare-degree protection -------------

@pytest.mark.parametrize(
    "unsafe_answer",
    [
        "Apply to the University of Oxford.",
        "Your best option is Scholarship for Women in STEM.",
        "Go with Fellowship for Women in Science.",
        "Apply to the Ministry of Education Grant.",
        "Apply to the Master of Science Fellowship.",
    ],
)
def test_lowercase_connector_unsafe_opportunities_blocked(unsafe_answer: str):
    resp = _run_chat({"answer": unsafe_answer, "referenced_opportunity_ids": []})
    assert _is_fallback(resp), f"expected fallback for: {unsafe_answer}"


@pytest.mark.parametrize(
    "safe_answer",
    [
        "Focus on your Foundations of Machine Learning portfolio.",
        "Prepare for a Master of Science in Computer Science.",
        "Apply for Master of Science programmes.",
        "Check Terms and Conditions before applying.",
        "Improve your Knowledge of Linear Algebra.",
        # All 6 A1 ordinary-advice strings adapted to ENTRIES:
        "Start with c1, the Alpha Scholarship: its deadline is 6 March 2027.",
        "The Beta Grant is a weak match, so treat it as a backup.",
        "Focus on your Machine Learning portfolio before you apply.",
        "Prioritise strengthening your Computer Science foundations this month.",
        "Apply for Master's programmes only after you check the Data Science requirements.",
        "Join a Machine Learning study group and choose Machine Learning electives.",
    ],
)
def test_lowercase_connector_ordinary_advice_kept(safe_answer: str):
    resp = _run_chat({"answer": safe_answer, "referenced_opportunity_ids": []})
    assert not _is_fallback(resp), f"falsely rejected safe advice: {safe_answer}"
    assert resp.answer == safe_answer


def test_shortened_recommended_name_allowed_while_shortened_non_recommended_blocked():
    entries = [
        {
            "id": "c1",
            "name": "AI Master's Scholarship in Europe",
            "source_url": "https://alpha.example.org/apply",
            "priority_label": "high-priority (apply-ready)",
            "actionability_status": "actionable",
        },
        {
            "id": "c2",
            "name": "Beta Summer Grant",
            "source_url": "https://beta.example.org/apply",
            "priority_label": "weak match — not a recommended target",
            "actionability_status": "actionable",
        },
    ]
    safe = _run_chat(
        {"answer": "Apply to the AI Master's Scholarship.", "referenced_opportunity_ids": ["c1"]},
        recommended_ids={"c1"},
        entries=entries,
    )
    assert not _is_fallback(safe), safe.answer

    unsafe = _run_chat(
        {"answer": "Apply to the Beta Summer.", "referenced_opportunity_ids": []},
        recommended_ids={"c1"},
        entries=entries,
    )
    assert _is_fallback(unsafe), unsafe.answer


# 5. Word-boundary ID safety ---------------------------------------------------

def test_word_boundary_id_matching_does_not_confuse_c1_with_c10_or_topic1():
    entries = [
        {
            "id": "c1",
            "name": "Beta Grant",
            "source_url": "https://beta.example.org/apply",
            "priority_label": "weak match — not a recommended target",
            "actionability_status": "actionable",
        },
        {
            "id": "c10",
            "name": "Alpha Scholarship",
            "source_url": "https://alpha.example.org/apply",
            "priority_label": "high-priority (apply-ready)",
            "actionability_status": "actionable",
        },
    ]
    safe = _run_chat(
        {
            "answer": "Prioritize c10 as your target and focus on topic1 preparation.",
            "facts_used": ["c10 is actionable"],
            "referenced_opportunity_ids": ["c10"],
        },
        recommended_ids={"c10"},
        entries=entries,
    )
    assert not _is_fallback(safe), safe.answer
    assert safe.referenced_opportunity_ids == ["c10"]

    unsafe = _run_chat(
        {
            "answer": "Prioritize c1 instead.",
            "referenced_opportunity_ids": [],
        },
        recommended_ids={"c10"},
        entries=entries,
    )
    assert _is_fallback(unsafe), unsafe.answer


@pytest.mark.parametrize(
    "payload",
    [
        {"answer": "Beta Grant is verified and is your best option; apply now.", "referenced_opportunity_ids": []},
        {"answer": "Apply to Alpha Scholarship and Stanford AI Fellowship.", "referenced_opportunity_ids": ["c1"]},
        {"answer": "Apply to Horizon 2020 Fellowship.", "referenced_opportunity_ids": []},
        {"answer": "See HTTPS://evil.example.org/apply for details.", "referenced_opportunity_ids": []},
        {"answer": "Check your requirements.", "facts_used": ["Submit your application to Beta Grant."], "referenced_opportunity_ids": []},
        {"answer": "Check your requirements.", "key_considerations": ["Submit your application to Stanford AI Fellowship."], "referenced_opportunity_ids": []},
    ],
)
def test_qa_bypass_regressions_are_blocked(payload: dict):
    resp = _run_chat(payload)
    assert _is_fallback(resp), f"expected fallback for: {payload}"


def test_backticked_allowed_url_is_kept():
    resp = _run_chat(
        {
            "answer": "Alpha Scholarship official link: `https://alpha.example.org/apply`.",
            "referenced_opportunity_ids": ["c1"],
        }
    )
    assert not _is_fallback(resp), resp.answer
