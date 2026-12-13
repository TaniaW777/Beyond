"""DQ7 review fixes approved by the user on 2026-11-29 (docs/RELEASE_READINESS.md §2).

A1: ordinary advice that names a field or skill is not replaced by the fallback;
    invented opportunities, unknown links and weak options pushed as targets
    still are.
A2: the fallback names the recommended target when one exists and keeps the
    "no current application recommendation" sentence only when none exists.
A3: the fallback shows no internal field names.
"""
import json

import pytest

from backend.app.advisor.chat import NO_RECOMMENDATION_ANSWER, AdvisorService
from backend.app.llm.base import LLMChain
from backend.tests.fakes import FakeLLM

ENTRIES = [
    {"id": "c1", "name": "AI Master's Scholarship", "source_url": "https://scholar.example.org/ai",
     "priority_label": "high-priority (strong fit)", "actionability_status": "actionable"},
    {"id": "c2", "name": "ML Summer Internship", "source_url": "https://intern.example.org/ml",
     "priority_label": "weak match — not a recommended target", "actionability_status": "actionable"},
]


def _guard(answer: str, recommended: set[str], entries=ENTRIES):
    svc = AdvisorService(LLMChain([FakeLLM()]))
    svc._current_context = "SESSION CONTEXT\n" + json.dumps({"report_2e": {"entries": entries}})
    return svc._parse(json.dumps({"answer": answer}), "fake", {e["id"] for e in entries}, recommended)


def _fired(resp) -> bool:
    return resp.answer.startswith("I can't answer that safely") or resp.answer == NO_RECOMMENDATION_ANSWER


@pytest.mark.parametrize("answer", [
    "Start with c1, the AI Master's Scholarship: its deadline is 6 March 2027.",
    "The ML Summer Internship is a weak match, so treat it as a backup.",
    "Focus on your Machine Learning portfolio before you apply.",
    "Prioritise strengthening your Computer Science foundations this month.",
    "Apply for Master's programmes only after you check the Data Science requirements.",
    "Join a Machine Learning study group and choose Machine Learning electives.",
])
def test_a1_ordinary_advice_is_kept(answer):
    resp = _guard(answer, {"c1"})
    assert not _fired(resp), resp.answer
    assert resp.answer == answer


@pytest.mark.parametrize("answer", [
    "Apply to the Stanford AI Fellowship next year.",                 # invented, opportunity noun
    "You should go with Google Summer of Code instead.",               # invented, after an application verb
    "Apply to the ML Summer Internship now, it is your best option.",  # weak option pushed as a target
    "See https://example.com/other for more.",                         # unknown link
    "Prioritize c2 as your best application target.",                  # weak option by id
    # regression found 2026-11-29 after A1: strong target language + unknown name
    "Your best option is Google Summer of Code.",
    "The Rhodes Trust is your strongest application target.",
    "Consider MLH Fellowship as your top choice.",
])
def test_a1_unsafe_answers_are_still_replaced(answer):
    assert _fired(_guard(answer, {"c1"}))


def test_a2_fallback_names_the_recommended_target_when_one_exists():
    resp = _guard("Apply to the Stanford AI Fellowship next year.", {"c1"})
    assert resp.answer.startswith("I can't answer that safely")
    assert "AI Master's Scholarship" in resp.answer
    assert "No current application recommendation" not in resp.answer
    assert "Stanford" not in resp.answer and "ML Summer Internship" not in resp.answer


def test_a2_fallback_lists_several_recommended_targets():
    entries = ENTRIES + [{"id": "c3", "name": "Data Science Fellowship", "source_url": "https://f.example.org",
                          "priority_label": "high-priority (strong fit)", "actionability_status": "actionable"}]
    resp = _guard("Apply to the Stanford AI Fellowship next year.", {"c1", "c3"}, entries)
    assert "Your current recommended targets are AI Master's Scholarship and Data Science Fellowship" in resp.answer


def test_a2_no_recommendation_sentence_only_when_none_exists():
    assert _guard("Apply to the Stanford AI Fellowship next year.", set()).answer == NO_RECOMMENDATION_ANSWER
    assert _guard("Apply to the Stanford AI Fellowship next year.", None).answer == NO_RECOMMENDATION_ANSWER


def test_a2_a_recommended_but_not_actionable_entry_is_not_named():
    entries = [dict(ENTRIES[0], actionability_status="unknown_timing"), ENTRIES[1]]
    assert _guard("Apply to the Stanford AI Fellowship next year.", {"c1"}, entries).answer == NO_RECOMMENDATION_ANSWER


def test_a3_fallback_shows_no_internal_field_names():
    resp = _guard("Apply to the Stanford AI Fellowship next year.", {"c1"})
    shown = " ".join([resp.answer, *resp.key_considerations, *resp.uncertainties, *resp.next_steps, resp.disclaimer or ""])
    for internal in ("priority_label", "recommended_application_target_ids", "Recommendation guard", "_ids"):
        assert internal not in shown
    assert resp.disclaimer is None
    assert resp.referenced_opportunity_ids == []
