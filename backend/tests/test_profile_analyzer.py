import json

import pytest

from backend.app.analysis.profile_analyzer import AnalysisError, ProfileAnalyzer
from backend.app.llm.base import LLMChain
from backend.tests.fakes import FakeLLM

GOOD = json.dumps({
    "narrative_summary": "CS student seeking a fully funded ML/AI Master's.",
    "user_evidence": [
        {"kind": "graduation_date", "value": "July/August 2027"},
        {"kind": "other", "value": "Computer Science student"}],
    "goals": ["Fully funded Master's in ML/AI"],
    "constraints": [
        {"kind": "graduation_timing", "value": "July/August 2027", "explicitly_stated": True},
        {"kind": "funding_requirement", "value": "Fully funded", "explicitly_stated": True}],
    "profile_gaps": [
        {"area": "publications", "why_it_matters": "research-track eligibility", "severity": "medium"}],
    "profile_uncertainties": [
        {"point": "exact graduation date", "how_to_resolve": "confirm with university"}],
    "search_signals": {
        "current_field": "Computer Science", "target_field": "ML/AI",
        "expected_graduation": "July/August 2027", "target_degree": "Master's",
        "funding_requirement": "Fully funded", "geography": None,
        "level_of_study_detail": None, "additional": {}},
})


def analyzer_with(content: str) -> ProfileAnalyzer:
    return ProfileAnalyzer(LLMChain([FakeLLM("fake", content=content)]))


def test_contract_sections_preserved():
    a = analyzer_with(GOOD).analyze("Computer Science student graduating July/August 2027...")
    # every amendment-required section exists and is populated
    assert a.user_evidence and a.goals and a.constraints
    assert a.profile_gaps and a.profile_uncertainties
    s = a.search_signals
    assert s.current_field == "Computer Science"
    assert s.target_field == "ML/AI"
    assert s.expected_graduation == "July/August 2027"
    assert s.target_degree == "Master's"
    assert s.funding_requirement == "Fully funded"
    assert s.geography is None            # unknown stays null — never guessed
    assert a.provider == "fake"
    assert a.analyzed_at is not None


def test_null_signals_allowed_for_minimal_profiles():
    minimal = json.dumps({"narrative_summary": "", "search_signals": {}})
    a = analyzer_with(minimal).analyze("hello")
    assert a.search_signals.current_field is None
    assert a.constraints == []


def test_repair_retry_recovers_from_bad_json():
    # first response invalid, repair response valid: FakeLLM always returns the
    # same content, so use a chain where provider1 is garbage and provider2 good
    chain = LLMChain([FakeLLM("bad", content="not json at all"),
                      FakeLLM("good", content=GOOD)])
    a = ProfileAnalyzer(chain).analyze("profile text")
    assert a.provider == "good"          # chain failover handled the bad output


def test_unparseable_output_raises_analysis_error():
    with pytest.raises(AnalysisError):
        analyzer_with("totally not json").analyze("profile text")


def test_empty_input_rejected():
    with pytest.raises(AnalysisError):
        analyzer_with(GOOD).analyze("   ")


def test_markdown_fences_stripped():
    fenced = "```json\n" + GOOD + "\n```"
    a = analyzer_with(fenced).analyze("profile")
    assert a.search_signals.target_field == "ML/AI"


def test_sections_A_to_J_present_with_evidence_refs():
    import json as _json
    full = _json.loads(GOOD)
    full.update({
        "profile_snapshot": "snapshot",
        "strengths": [{"statement": "hackathon win shows applied ML",
                       "basis": "fact", "evidence_refs": ["achievements_awards"]}],
        "technical_capabilities": [{"skill": "TensorFlow", "basis": "inference",
                                    "evidence_refs": ["projects"]}],
        "gaps": [{"area": "publications", "why_it_matters": "research eligibility",
                  "severity": "high", "missing_evidence": "none"}],
        "preparation_priorities": [{"priority": "high", "action": "research project",
                                    "addresses_gap": "publications"}],
    })
    a = analyzer_with(_json.dumps(full)).analyze("profile")
    assert a.profile_snapshot == "snapshot"
    assert a.strengths[0].basis == "fact"
    assert a.strengths[0].evidence_refs == ["achievements_awards"]
    assert a.technical_capabilities[0].basis == "inference"   # flagged, not a fact
    assert a.gaps[0].why_it_matters
    assert a.preparation_priorities[0].addresses_gap == "publications"


def test_structured_profile_input_accepted():
    from backend.app.schemas import ProfileInput
    p = ProfileInput(current_degree_program="BSc CS", country="Kenya",
                     technical_skills=["Python"], career_goals=["funded Master's"])
    a = analyzer_with(GOOD).analyze(p)
    assert a.search_signals.current_field == "Computer Science"


def test_empty_structured_profile_rejected():
    from backend.app.schemas import ProfileInput
    with pytest.raises(AnalysisError, match="empty"):
        analyzer_with(GOOD).analyze(ProfileInput())


# --- Phase 2B B1: immediate_priority (spec rev 118 §4.2) ----------------------

class RecordingLLM(FakeLLM):
    def complete(self, messages, **k):
        self.messages = messages
        return super().complete(messages, **k)


def test_prompt_contains_immediate_priority_and_rule():
    from backend.app.schemas import ProfileInput
    llm = RecordingLLM("fake", content=GOOD)
    ProfileAnalyzer(LLMChain([llm])).analyze(ProfileInput(
        immediate_priority="A funded Master's in data science"))
    system, user = llm.messages[0]["content"], llm.messages[1]["content"]
    assert "immediate_priority: A funded Master's in data science" in user
    assert "immediate_priority is the user's current objective" in system
    assert "Order preparation_priorities by relevance to it" in system


def test_analysis_never_takes_priority_from_the_model():
    """The model's output may contain an immediate_priority; the analyzer
    result keeps it only until submit_profile overwrites it from the request
    (checked end to end in test_profile_contract.py)."""
    from backend.app.schemas import ProfileAnalysis
    assert "immediate_priority" in ProfileAnalysis.model_fields
    a = analyzer_with(GOOD).analyze("profile text")
    assert a.immediate_priority is None
