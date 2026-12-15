"""Unit tests for DQ1: Multi-Objective Intake and Validation.

Covers:
- Immediate internship objective.
- Scholarship objective.
- Multiple independent objectives across fields.
- Immediate internship + future career aspiration (horizon classification).
- Paid vs unpaid constraints.
- English profile input.
- French profile input.
- Repeated/duplicate objectives.
- Hallucinated quote rejection.
- Empty or ambiguous input.
- LLM extraction failure and keyword fallback.
"""
import pytest

from backend.app.analysis.objectives import _VALID_TYPES, validate_objectives
from backend.app.schemas import Objective, ObjectiveType, ProfileInput, ProfileAnalysis, SearchIntent


def test_immediate_internship_objective():
    profile = ProfileInput(
        immediate_priority="I need a paid summer internship in machine learning.",
        target_fields_specializations=["Machine Learning"],
    )
    raw = [
        Objective(
            id="raw1",
            type="internship",
            field="Machine Learning",
            compensation="paid",
            horizon="now",
            quote="paid summer internship in machine learning",
            source_fields=["immediate_priority"],
        )
    ]
    objs = validate_objectives(raw, profile)
    assert len(objs) == 1
    o = objs[0]
    assert o.type == "internship"
    assert o.horizon == "now"
    assert o.compensation == "paid"
    assert "immediate_priority" in o.source_fields
    assert "machine learning" in o.quote.lower()


def test_scholarship_objective():
    profile = ProfileInput(
        immediate_priority="Looking for a fully funded master's scholarship in robotics.",
        target_fields_specializations=["Robotics"],
    )
    raw = [
        Objective(
            id="raw1",
            type="scholarship",
            field="Robotics",
            level="Master's",
            compensation="paid",
            horizon="now",
            quote="fully funded master's scholarship in robotics",
            source_fields=["immediate_priority"],
        )
    ]
    objs = validate_objectives(raw, profile)
    assert len(objs) == 1
    assert objs[0].type == "scholarship"
    assert objs[0].level == "Master's"
    assert objs[0].horizon == "now"


def test_multiple_independent_objectives_across_fields():
    profile = ProfileInput(
        immediate_priority="Find a paid software engineering internship for summer 2026.",
        career_goals=["Complete a funded MSc in Artificial Intelligence."],
        personal_story_background="Passionate about open-source and backend systems.",
        target_fields_specializations=["Computer Science"],
    )
    raw = [
        Objective(
            id="raw1",
            type="internship",
            field="Software Engineering",
            compensation="paid",
            horizon="now",
            quote="paid software engineering internship",
            source_fields=["immediate_priority"],
        ),
        Objective(
            id="raw2",
            type="scholarship",
            field="Artificial Intelligence",
            level="MSc",
            compensation="paid",
            horizon="now",
            quote="funded MSc in Artificial Intelligence",
            source_fields=["career_goals"],
        ),
    ]
    objs = validate_objectives(raw, profile)
    assert len(objs) == 2
    types = {o.type for o in objs}
    assert types == {"internship", "scholarship"}


def test_immediate_vs_future_aspiration_horizon():
    profile = ProfileInput(
        immediate_priority="Secure an industry internship immediately.",
        career_goals=["In the long term, eventually pursue a PhD in 5 years."],
    )
    raw = [
        Objective(
            id="raw1",
            type="internship",
            field="Computer Science",
            horizon="now",
            quote="industry internship immediately",
            source_fields=["immediate_priority"],
        ),
        Objective(
            id="raw2",
            type="degree_program",
            field="Computer Science",
            level="PhD",
            horizon="later",
            quote="eventually pursue a PhD in 5 years",
            source_fields=["career_goals"],
        ),
    ]
    objs = validate_objectives(raw, profile)
    assert len(objs) == 2
    internship = next(o for o in objs if o.type == "internship")
    phd = next(o for o in objs if o.type == "degree_program")
    assert internship.horizon == "now"
    assert phd.horizon == "later"


def test_paid_vs_unpaid_constraints():
    profile_paid = ProfileInput(
        immediate_priority="Only seeking paid co-op placements.",
    )
    objs_paid = validate_objectives([], profile_paid)
    assert any(o.compensation == "paid" for o in objs_paid)

    profile_unpaid = ProfileInput(
        immediate_priority="Open to unpaid volunteer research lab positions.",
    )
    objs_unpaid = validate_objectives([], profile_unpaid)
    assert any(o.compensation == "unpaid" for o in objs_unpaid)


def test_french_profile_input():
    profile = ProfileInput(
        immediate_priority="Je cherche un stage rémunéré en vision par ordinateur.",
        career_goals=["Obtenir une bourse de recherche pour doctorat."],
        target_fields_specializations=["Informatique"],
    )
    # Test keyword fallback with French input
    objs = validate_objectives([], profile)
    assert len(objs) >= 1
    types = {o.type for o in objs}
    assert "internship" in types or "scholarship" in types or "research_position" in types
    assert any(o.compensation == "paid" for o in objs)


def test_repeated_duplicate_objectives_consolidated():
    profile = ProfileInput(
        immediate_priority="I want an internship in cybersecurity.",
        career_goals=["My goal is an internship in cybersecurity."],
        target_fields_specializations=["Cybersecurity"],
    )
    raw = [
        Objective(
            id="raw1",
            type="internship",
            field="Cybersecurity",
            horizon="now",
            quote="internship in cybersecurity",
            source_fields=["immediate_priority"],
        ),
        Objective(
            id="raw2",
            type="internship",
            field="Cybersecurity",
            horizon="now",
            quote="internship in cybersecurity",
            source_fields=["career_goals"],
        ),
    ]
    objs = validate_objectives(raw, profile)
    assert len(objs) == 1
    assert "immediate_priority" in objs[0].source_fields
    assert "career_goals" in objs[0].source_fields


def test_hallucinated_quote_rejection():
    profile = ProfileInput(
        immediate_priority="Need a web development internship.",
        target_fields_specializations=["Web Development"],
    )
    # LLM hallucinated an objective not in the user's text
    raw = [
        Objective(
            id="raw1",
            type="scholarship",
            field="Medical School Surgery",
            level="MD",
            horizon="now",
            quote="fully funded medical surgery residency program",
            source_fields=["immediate_priority"],
        ),
        Objective(
            id="raw2",
            type="internship",
            field="Web Development",
            horizon="now",
            quote="web development internship",
            source_fields=["immediate_priority"],
        ),
    ]
    objs = validate_objectives(raw, profile)
    # The hallucinated surgery objective must be dropped
    assert len(objs) == 1
    assert objs[0].type == "internship"
    assert "surgery" not in (objs[0].field or "").lower()


def test_empty_or_ambiguous_input():
    empty_profile = ProfileInput(
        immediate_priority="   ",
        personal_story_background="",
        career_goals=[],
    )
    objs = validate_objectives([], empty_profile)
    assert isinstance(objs, list)


def test_llm_extraction_failure_keyword_fallback():
    profile = ProfileInput(
        immediate_priority="Looking for summer internship opportunities.",
        target_fields_specializations=["Data Science"],
    )
    # Pass empty raw_objectives to simulate LLM extraction omission
    objs = validate_objectives([], profile)
    assert len(objs) >= 1
    assert any(o.type == "internship" for o in objs)
    assert objs[0].source_fields == ["immediate_priority"]


def test_all_canonical_objective_types_supported_and_invalid_coerced():
    canonical = (
        "internship", "job", "part_time_job", "scholarship", "fellowship",
        "degree_program", "research_position", "training", "competition",
        "grant", "other",
    )
    assert {t.value for t in ObjectiveType} == set(canonical)
    assert _VALID_TYPES == set(canonical)

    for idx, otype in enumerate(canonical):
        quote = f"seeking {otype.replace('_', ' ')} opportunity {idx}"
        profile = ProfileInput(immediate_priority=quote)
        validated = validate_objectives(
            [Objective(id="raw", type=otype, quote=quote, source_fields=["immediate_priority"])],
            profile,
        )
        assert len(validated) == 1
        assert validated[0].type == otype

    # Case/whitespace normalization vs invalid/blank coercion to "other"
    padded = Objective(id="o1", type="  TRAINING  ", quote="training opportunity")
    assert padded.type == ObjectiveType.TRAINING
    assert str(padded.type) == "training"

    for invalid in ("bootcamp_special", "", None):
        bad = Objective(id="o2", type=invalid, quote="my special goal")  # type: ignore[arg-type]
        assert bad.type == ObjectiveType.OTHER

    profile = ProfileInput(immediate_priority="Seeking special unknown goal next semester.")
    validated_bad = validate_objectives(
        [Objective(id="raw", type="invalid_type_xyz", quote="special unknown goal", source_fields=["immediate_priority"])],
        profile,
    )
    assert len(validated_bad) == 1
    assert validated_bad[0].type == ObjectiveType.OTHER


def test_career_goal_supplementation_and_unsearched_horizon_preservation():
    """Journey 2 scenario: immediate Master's + internship alongside long-term researcher goal."""
    from backend.app.discovery.queries import QueryGenerator

    profile = ProfileInput(
        immediate_priority="A funded Master's degree in Machine Learning or a paid summer ML research internship",
        target_fields_specializations=["Machine Learning"],
        career_goals=["Within five to ten years, work as an applied machine learning researcher focusing on reliable AI systems."],
    )
    # Simulate LLM returning only the 2 immediate objectives and omitting career_goals
    raw = [
        Objective(
            id="raw1",
            type="degree_program",
            field="Machine Learning",
            level="Master's",
            compensation="paid",
            horizon="now",
            quote="A funded Master's degree in Machine Learning",
            source_fields=["immediate_priority"],
        ),
        Objective(
            id="raw2",
            type="internship",
            field="Machine Learning",
            compensation="paid",
            horizon="now",
            quote="a paid summer ML research internship",
            source_fields=["immediate_priority"],
        ),
    ]
    objs = validate_objectives(raw, profile)
    assert len(objs) == 3
    masters = next(o for o in objs if o.type == "degree_program")
    intern = next(o for o in objs if o.type == "internship")
    career = next(o for o in objs if "career_goals" in o.source_fields)
    assert masters.horizon == "now"
    assert intern.horizon == "now"
    assert career.type == "research_position"
    assert career.horizon == "later"

    analysis = ProfileAnalysis(search_signals={"target_field": "Machine Learning", "target_degree": "Master's", "funding_requirement": "funded", "objectives": objs})
    intent = SearchIntent.from_analysis(analysis)
    assert [o.id for o in intent.objectives] == [masters.id, intern.id]
    assert [o.id for o in intent.unsearched_objectives] == [career.id]

    queries = QueryGenerator(max_queries=4).generate(intent)
    assert all(q["objective_id"] in {masters.id, intern.id} for q in queries)
    assert [o.id for o in intent.unsearched_objectives] == [career.id]
