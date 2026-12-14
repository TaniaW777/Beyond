"""Unit tests for DQ2: Objective-Aware Search Intent and Query Generation.

Covers:
- Internship objective generates internship queries (no scholarship queries).
- Job objective generates job queries.
- Scholarship objective generates funding queries.
- Fair query allocation across multiple objectives (round-robin).
- Future aspirations do not consume search slots and are preserved in unsearched_objectives.
- Queries never include literal 'None' or 'null'.
- max_queries budget cap strictly respected.
- Backward compatibility when no objectives are present.
- Unserved objectives recorded in unsearched_objectives.
"""
import pytest

from backend.app.discovery.queries import QueryGenerator
from backend.app.schemas import Objective, ProfileAnalysis, SearchIntent


def test_internship_objective_generates_internship_queries_only():
    obj = Objective(
        id="o1",
        type="internship",
        field="machine learning",
        compensation="paid",
        horizon="now",
        quote="paid internship in machine learning",
        source_fields=["immediate_priority"],
    )
    intent = SearchIntent(
        primary_goal="paid internship in machine learning",
        target_fields=["machine learning"],
        objectives=[obj],
    )
    queries = QueryGenerator(max_queries=4).generate(intent)
    assert len(queries) >= 1
    for q in queries:
        query_text = q["query"].lower()
        # Must be internship-related
        assert "intern" in query_text
        # Must NOT be a graduate scholarship query
        assert "scholarship" not in query_text
        assert "fellowship" not in query_text


def test_job_objective_generates_job_queries():
    obj = Objective(
        id="o1",
        type="job",
        field="data engineering",
        compensation="paid",
        horizon="now",
        quote="entry level data engineering job",
        source_fields=["immediate_priority"],
    )
    intent = SearchIntent(
        primary_goal="entry level data engineering job",
        target_fields=["data engineering"],
        objectives=[obj],
    )
    queries = QueryGenerator(max_queries=4).generate(intent)
    assert len(queries) >= 1
    for q in queries:
        query_text = q["query"].lower()
        assert any(k in query_text for k in ("job", "positions", "employment", "career", "roles"))


def test_scholarship_objective_generates_scholarship_queries():
    obj = Objective(
        id="o1",
        type="scholarship",
        field="bioinformatics",
        level="Master's",
        compensation="paid",
        horizon="now",
        quote="fully funded bioinformatics scholarship",
        source_fields=["immediate_priority"],
    )
    intent = SearchIntent(
        primary_goal="bioinformatics scholarship",
        target_fields=["bioinformatics"],
        objectives=[obj],
    )
    queries = QueryGenerator(max_queries=4).generate(intent)
    assert len(queries) >= 1
    assert any("scholarship" in q["query"].lower() for q in queries)


def test_fair_query_allocation_across_multiple_objectives():
    obj1 = Objective(
        id="o1",
        type="internship",
        field="computer vision",
        compensation="paid",
        horizon="now",
        quote="computer vision internship",
        source_fields=["immediate_priority"],
    )
    obj2 = Objective(
        id="o2",
        type="scholarship",
        field="robotics",
        level="MSc",
        compensation="paid",
        horizon="now",
        quote="robotics scholarship",
        source_fields=["career_goals"],
    )
    intent = SearchIntent(
        primary_goal="internship and scholarship",
        target_fields=["computer science"],
        objectives=[obj1, obj2],
    )
    queries = QueryGenerator(max_queries=4).generate(intent)
    assert len(queries) == 4

    internship_queries = [q for q in queries if q["theme"].startswith("internship:")]
    scholarship_queries = [q for q in queries if q["theme"].startswith("scholarship:")]

    # 4 queries divided equally 2 and 2 round-robin
    assert len(internship_queries) == 2
    assert len(scholarship_queries) == 2
    assert all("intern" in q["query"].lower() for q in internship_queries)
    assert all("scholarship" in q["query"].lower() for q in scholarship_queries)


def test_future_aspirations_do_not_consume_search_slots():
    immediate = Objective(
        id="o1",
        type="internship",
        field="software engineering",
        horizon="now",
        quote="summer software engineering internship",
        source_fields=["immediate_priority"],
    )
    future = Objective(
        id="o2",
        type="degree_program",
        field="theoretical computer science",
        level="PhD",
        horizon="later",
        quote="eventually pursue a PhD in 5 years",
        source_fields=["career_goals"],
    )
    intent = SearchIntent(
        primary_goal="summer internship",
        target_fields=["software engineering"],
        objectives=[immediate, future],
    )
    queries = QueryGenerator(max_queries=4).generate(intent)

    # All generated queries must serve the immediate objective
    assert all("intern" in q["query"].lower() for q in queries)
    # Future aspiration PhD must NOT consume any search slots
    assert not any("phd" in q["query"].lower() for q in queries)
    # Future objective must be recorded in unsearched_objectives
    unsearched_ids = {u.id for u in intent.unsearched_objectives}
    assert "o2" in unsearched_ids


def test_queries_never_include_literal_none_or_null():
    # Sparse profile with missing degree, geography, and level
    intent = SearchIntent(
        target_fields=["machine learning"],
        target_degree=None,
        geography=None,
        current_level=None,
        signals_to_explore=["publications"],
    )
    queries = QueryGenerator(max_queries=10).generate(intent)
    for q in queries:
        words = q["query"].lower().split()
        assert "none" not in words
        assert "null" not in words
        assert "none" not in q["query"].lower().replace("none of", "")


def test_max_queries_cap_strictly_respected():
    obj = Objective(
        id="o1",
        type="scholarship",
        field="mathematics",
        horizon="now",
        quote="math scholarship",
        source_fields=["immediate_priority"],
    )
    intent = SearchIntent(
        target_fields=["mathematics"],
        objectives=[obj],
    )
    for cap in (1, 2, 3, 4):
        qs = QueryGenerator(max_queries=cap).generate(intent)
        assert len(qs) <= cap


def test_backward_compatibility_without_objectives():
    # Legacy intent without any objectives
    intent = SearchIntent(
        primary_goal="funded Master's in ML/AI",
        target_fields=["ML/AI"],
        target_degree="Master's",
        funding_requirement="Fully funded",
        signals_to_explore=["publications"],
    )
    queries = QueryGenerator().generate(intent)
    assert len(queries) >= 3
    themes = {q["theme"] for q in queries}
    assert "funding" in themes
    assert "lesser_known" in themes


def test_unserved_objectives_recorded():
    objs = [
        Objective(
            id=f"o{i}",
            type="internship" if i % 2 == 0 else "scholarship",
            field=f"field_{i}",
            horizon="now",
            quote=f"goal {i}",
            source_fields=["immediate_priority"],
        )
        for i in range(1, 6)
    ]
    intent = SearchIntent(
        objectives=objs,
    )
    # Budget cap of 3 with 5 immediate objectives
    queries = QueryGenerator(max_queries=3).generate(intent)
    assert len(queries) == 3

    # Objectives 4 and 5 could not get query slots and must be in unsearched_objectives
    unsearched_ids = {u.id for u in intent.unsearched_objectives}
    assert "o4" in unsearched_ids or "o5" in unsearched_ids


@pytest.mark.parametrize(
    ("otype", "prefix", "expected_keyword"),
    [
        ("training", "training:", "training"),
        ("competition", "competition:", "competition"),
        ("grant", "grant:", "grant"),
    ],
)
def test_canonical_grant_training_competition_queries(otype, prefix, expected_keyword):
    obj = Objective(
        id="o1",
        type=otype,
        field="machine learning",
        horizon="now",
        quote=f"seeking {otype} in machine learning",
        source_fields=["immediate_priority"],
    )
    intent = SearchIntent(objectives=[obj])
    queries = QueryGenerator(max_queries=4).generate(intent)
    assert len(queries) >= 1
    assert all(q["theme"].startswith(prefix) for q in queries)
    assert any(expected_keyword in q["query"].lower() for q in queries)


@pytest.mark.parametrize("otype", ["job", "part_time_job", "internship", "training", "competition", "other"])
def test_funding_requirement_does_not_leak_fully_funded_into_non_funding_objectives(otype):
    obj = Objective(
        id="o1",
        type=otype,
        field="software engineering",
        compensation="unknown",
        horizon="now",
        quote=f"seeking {otype} in software engineering",
        source_fields=["immediate_priority"],
    )
    intent = SearchIntent(
        primary_goal=f"{otype} in software engineering",
        target_fields=["software engineering"],
        funding_requirement="Fully funded",
        objectives=[obj],
    )
    queries = QueryGenerator(max_queries=4).generate(intent)
    assert len(queries) >= 1
    assert all("fully funded" not in q["query"].lower() for q in queries)


@pytest.mark.parametrize("otype", ["scholarship", "degree_program"])
def test_funding_requirement_retains_fully_funded_for_academic_funding_objectives(otype):
    obj = Objective(
        id="o1",
        type=otype,
        field="machine learning",
        level="Master's",
        compensation="unknown",
        horizon="now",
        quote=f"fully funded {otype}",
        source_fields=["immediate_priority"],
    )
    intent = SearchIntent(
        primary_goal=f"fully funded {otype}",
        target_fields=["machine learning"],
        funding_requirement="Fully funded",
        objectives=[obj],
    )
    queries = QueryGenerator(max_queries=4).generate(intent)
    assert any("fully funded" in q["query"].lower() for q in queries)


def test_unfunded_degree_program_does_not_inject_fully_funded_or_assistantship_queries():
    obj = Objective(
        id="o1",
        type="degree_program",
        field="computer science",
        level="Master's",
        compensation="unknown",
        horizon="now",
        quote="Master's degree in computer science",
        source_fields=["immediate_priority"],
    )
    intent = SearchIntent(
        primary_goal="Master's degree in computer science",
        target_fields=["computer science"],
        funding_requirement=None,
        objectives=[obj],
    )
    queries = QueryGenerator(max_queries=4).generate(intent)
    assert len(queries) >= 1
    assert all("fully funded" not in q["query"].lower() for q in queries)
    assert all("assistantship" not in q["query"].lower() for q in queries)
