"""Regression tests for Milestone M2 structured context compaction."""
from __future__ import annotations

import json

from backend.app.advisor.chat import _context_candidate_sets, _fallback_answer
from backend.app.advisor.context import (
    MAX_CONTEXT_CHARS,
    _discovery_block,
    _matches_block,
    _plan_block,
    _profile_block,
    _report_block,
    _verified_block,
    build_advisor_context,
    recommendation_buckets,
)
from backend.app.matching.scoring import MatchingService
from backend.app.planning.generator import ActionPlanGenerator
from backend.app.reporting.generator import ReportGenerator
from backend.app.schemas import (
    Claim,
    ClaimCategory,
    ClaimStatus,
    EvidenceItem,
    OpportunityCandidate,
    OpportunityNextSteps,
    ProfileAnalysis,
    ProfileConstraint,
    ProfileGap,
    SourceClassification,
    VerifiedOpportunity,
)
from backend.tests.test_advisor_2g import build_context_parts, opp
from backend.tests.test_matching_2d import claim, profile, vopp

SVC = MatchingService()


def _dense_discovery_record(n_queries: int = 25) -> dict:
    return {
        "provenance_version": 1,
        "status": "partial",
        "complete": False,
        "provider": {"name": "tavily", "available": True},
        "fallback_used": False,
        "fallback_provider": None,
        "degraded_reason": "Some queries timed out while searching external sources.",
        "queries": [
            {
                "query_index": i,
                "theme": f"scholarship:funded:{i}",
                "query": f"confidential query text {i}",
                "objective_id": "o1" if i % 2 == 0 else "o2",
            }
            for i in range(n_queries)
        ],
        "query_runs": [
            {
                "query_index": i,
                "theme": f"scholarship:funded:{i}",
                "status": "ok" if i < n_queries - 2 else "error",
                "outcome": "success" if i < n_queries - 2 else "rate_limited",
                "error_category": None if i < n_queries - 2 else "rate_limited",
                "http_status": 200 if i < n_queries - 2 else 429,
                "retry_count": 0 if i < n_queries - 2 else 2,
                "candidates": 3,
                "duration_ms": 120 + i,
            }
            for i in range(n_queries)
        ],
        "objectives": [
            {
                "id": f"o{j}",
                "horizon": "now",
                "query_indices": [0, 1, 2],
                "attempted_query_indices": [0, 1, 2],
                "found_candidate_ids": ["c1", "c2", "c3", "c4", "c5"],
                "selected_candidate_ids": ["c1", "c2", "c3", "c4", "c5"],
                "excluded_wrong_type_candidate_ids": ["wx1"],
            }
            for j in range(1, 5)
        ],
        "unsearched_objective_ids": ["o5"],
        "unresolved_objective_ids": ["o2"],
        "failed_query_indices": [n_queries - 2, n_queries - 1],
        "failed_query_categories": ["rate_limited"],
        "selection_statistics": {"excluded_wrong_type": 2},
        "limitations": [
            "Discovery was partial due to provider rate limits on secondary queries. " + ("Detail " * 25),
            "Some secondary objectives remain unresolved pending additional searches. " + ("Detail " * 25),
            "Excluded wrong-type candidates were filtered before verification. " + ("Detail " * 25),
            "Additional long limitation note that should be trimmed in compaction. " + ("Detail " * 25),
        ],
    }


def _dense_session(*, claim_len: int = 240, n_queries: int = 25):
    p = profile(**{"geography": "Kenya"})
    p.narrative_summary = "Detailed student academic and research background. " * 25
    p.profile_snapshot = "Snapshot covering computer science, ML internships, and leadership. " * 20
    p.goals = [
        ("Goal 1: Secure a fully funded ML Master's programme with strong research supervision. " + ("x" * 1915)),
        ("Goal 2: Expand applied machine learning publications in healthcare and agriculture. " + ("y" * 1915)),
        ("Goal 3: Build sustainable collaborations with African and European research labs. " + ("z" * 1915)),
    ]
    p.constraints = [
        ProfileConstraint(kind="funding_requirement", value="Fully funded tuition and living stipend " + ("note " * 20), explicitly_stated=True),
        ProfileConstraint(kind="geographic_preference", value="Africa or Europe with visa sponsorship " + ("note " * 20), explicitly_stated=True),
    ]
    p.profile_gaps = [
        ProfileGap(area="research/publications", why_it_matters="Peer-reviewed venues strengthen admission competitiveness. " * 4, severity="high"),
        ProfileGap(area="recommendation_letters", why_it_matters="Strong academic referees require early coordination. " * 4, severity="medium"),
    ]
    p.user_evidence = [
        EvidenceItem(kind="graduation_date", value="July/August 2027 expected BSc completion " + ("details " * 15)),
        EvidenceItem(kind="experience", value="6-month fintech ML engineering internship " + ("details " * 15)),
        EvidenceItem(kind="language", value="English C2 fluent and academic writing " + ("details " * 15)),
    ]

    opps: list[VerifiedOpportunity] = []
    for idx in range(1, 6):
        cid = f"c{idx}"
        url = f"https://opportunities.example.org/program-{idx}/apply"
        claims = [
            Claim(
                field="degree_level",
                value="Master's programme " + ("detail " * (claim_len // 10)),
                status=ClaimStatus.VERIFIED,
                quote="Master's degree programme",
                category=ClaimCategory.DEGREE_LEVEL,
                evidence_ids=[f"ev{idx}a"],
                source_url=url,
            ),
            Claim(
                field="field",
                value="Machine Learning and Artificial Intelligence " + ("detail " * (claim_len // 10)),
                status=ClaimStatus.VERIFIED,
                quote="Machine Learning",
                category=ClaimCategory.FIELD,
                evidence_ids=[f"ev{idx}b"],
                source_url=url,
            ),
            Claim(
                field="funding",
                value="fully funded covering tuition and living stipend " + ("detail " * (claim_len // 10)),
                status=ClaimStatus.VERIFIED,
                quote="fully funded covering tuition and living",
                category=ClaimCategory.FUNDING,
                evidence_ids=[f"ev{idx}c"],
                source_url=url,
            ),
            Claim(
                field="citizenship_eligibility",
                value="students from across Africa " + ("detail " * (claim_len // 10)),
                status=ClaimStatus.VERIFIED,
                quote="students from across Africa",
                category=ClaimCategory.CITIZENSHIP_ELIGIBILITY,
                evidence_ids=[f"ev{idx}d"],
                source_url=url,
            ),
            Claim(
                field="program_duration",
                value="18 months full-time residential programme " + ("detail " * (claim_len // 10)),
                status=ClaimStatus.VERIFIED,
                quote="18 months",
                category=ClaimCategory.PROGRAM_DURATION,
                evidence_ids=[f"ev{idx}e"],
                source_url=url,
            ),
            Claim(
                field="language_requirements",
                value="English proficiency demonstrated through prior degree " + ("detail " * (claim_len // 10)),
                status=ClaimStatus.UNVERIFIED,
                quote="English proficiency",
                category=ClaimCategory.LANGUAGE_REQUIREMENTS,
                evidence_ids=[f"ev{idx}f"],
                source_url=url,
            ),
            Claim(
                field="academic_requirements",
                value=None if idx == 2 else "Upper second-class honours BSc in CS or Mathematics " + ("detail " * (claim_len // 10)),
                status=ClaimStatus.CONFLICTING if idx == 2 else ClaimStatus.VERIFIED,
                quote="GPA 3.5 vs GPA 3.0" if idx == 2 else "Upper second-class honours",
                category=ClaimCategory.ACADEMIC_REQUIREMENTS,
                evidence_ids=[f"ev{idx}g"],
                source_url=url,
                note="conflicting values preserved: GPA 3.5/4.0 on FAQ vs GPA 3.0/4.0 on admissions portal" if idx == 2 else None,
            ),
            Claim(
                field="deadline",
                value="15 January 2026" if idx == 5 else f"1{idx} January 2027",
                status=ClaimStatus.STALE if idx == 5 else ClaimStatus.VERIFIED,
                quote="Deadline",
                category=ClaimCategory.DEADLINE,
                evidence_ids=[f"ev{idx}h"],
                source_url=url,
                note="Previous cycle deadline preserved as stale" if idx == 5 else None,
            ),
        ]
        cand = OpportunityCandidate(
            candidate_id=cid,
            name=f"African AI Fellowship Cohort {idx}",
            organization=f"Institute of AI {idx}",
            url=url,
            source="live_search",
            objective_ids=["o1"],
        )
        v = VerifiedOpportunity(
            candidate=cand,
            candidate_id=cid,
            source_url=url,
            source_classification=SourceClassification.OFFICIAL_PROGRAM,
            claims=claims,
            overall_status="conflicting" if idx == 2 else "verified",
            conflicts=["academic_requirements"] if idx == 2 else [],
            stale_claims=["deadline"] if idx == 5 else [],
            unresolved=["language_requirements"],
        )
        opps.append(v)

    matches = [SVC.match_one(p, o) for o in opps]
    discovery = _dense_discovery_record(n_queries=n_queries)
    report = ReportGenerator().generate(p, matches, opps, discovery=discovery)
    for entry in report.entries:
        entry.deadline.note = "Official portal states cycle timing and supporting document cutoff. " * 4
        entry.funding.statement = "Full tuition waiver plus monthly living stipend and travel allowance. " * 4
    report.overview.ordering_basis = "Phase 2D fit-based ranking across eligibility, actionability, compatibility, funding, and confidence. " * 3
    report.overview.limitations = [
        "Report limitation note covering partial discovery and unverified language criteria. " * 3,
        "Second report limitation note regarding verification timestamps and cycle rollover. " * 3,
    ]
    plan = ActionPlanGenerator().generate(p, report)
    plan.overview.primary_objective = "Secure admission and full funding for a 2027 Machine Learning Master's programme. " * 4
    plan.opportunity_next_steps = [
        OpportunityNextSteps(
            candidate_id=e.candidate_id,
            name=e.name,
            rank=e.rank,
            status_line=f"Status for {e.candidate_id}: ready for verification and application prep. " * 2,
            steps=[
                f"Step 1 for {e.candidate_id}: confirm official portal requirements and transcripts. " * 2,
                f"Step 2 for {e.candidate_id}: draft statement of purpose tailored to ML research. " * 2,
                f"Step 3 for {e.candidate_id}: contact academic referees two months before deadline. " * 2,
            ],
        )
        for e in report.entries
    ]
    return p, opps, matches, report, plan, discovery


def _raw_stage0_len(p, opps, matches, report, plan, discovery) -> int:
    verified_ids = {v.candidate_id or v.candidate.candidate_id for v in opps}
    buckets = recommendation_buckets(report, matches)
    raw_ctx = {
        "profile_analysis_2a": _profile_block(p),
        "verified_opportunities_2c": _verified_block(opps),
        "matches_2d": _matches_block(matches),
        "report_2e": _report_block(report, matches),
        "action_plan_2f": _plan_block(plan),
        "discovery_2b": _discovery_block(discovery, verified_ids, matches, report),
        "recommended_application_target_ids": buckets["recommended_application_target_ids"],
        "strong_non_actionable_ids": buckets["strong_non_actionable_ids"],
        "lower_fit_ids": buckets["lower_fit_ids"],
        "excluded_or_unavailable_ids": buckets["excluded_or_unavailable_ids"],
        "recommendation_buckets": buckets,
    }
    return len(json.dumps(raw_ctx, ensure_ascii=False, default=str))


def test_dense_five_opportunity_session_compaction_and_guard_integrity():
    p, opps, matches, report, plan, discovery = _dense_session()
    assert _raw_stage0_len(p, opps, matches, report, plan, discovery) > 20_000

    ctx = build_advisor_context(p, opps, matches, report, plan, discovery=discovery)
    lines = ctx.split("\n")
    assert len(lines) == 4
    body = lines[2]
    assert len(body) <= MAX_CONTEXT_CHARS

    parsed = json.loads(body)
    entries = parsed["report_2e"]["entries"]
    assert len(entries) == 5
    for e in entries:
        for key in ("id", "name", "priority_label", "actionability_status", "source_url"):
            assert key in e and e[key]

    # Action plan preserves next steps for all 5 opportunities when compacted in Stages 1-3.
    assert "action_plan_2f" in parsed
    assert len(parsed["action_plan_2f"]["next_steps_by_opportunity"]) == 5
    assert "verified_opportunities_2c" in parsed
    assert "matches_2d" in parsed
    assert "discovery_2b" in parsed
    assert "queries" not in parsed["discovery_2b"]
    assert "query_outcomes" not in parsed["discovery_2b"]
    assert "per_objective" not in parsed["discovery_2b"]

    buckets = parsed["recommendation_buckets"]
    for key in (
        "recommended_application_target_ids",
        "strong_non_actionable_ids",
        "lower_fit_ids",
        "excluded_or_unavailable_ids",
    ):
        assert parsed[key] == buckets[key]

    recommended_ids = set(buckets["recommended_application_target_ids"])
    valid_ids = {e["id"] for e in entries}
    assert recommended_ids == {"c1", "c2", "c3", "c4"}  # c5 is stale -> future-cycle prep target

    allowed_names, non_recommended_names, allowed_urls = _context_candidate_sets(
        ctx, recommended_ids, valid_ids
    )
    assert allowed_names == {f"African AI Fellowship Cohort {i}" for i in range(1, 6)}
    assert non_recommended_names == {"African AI Fellowship Cohort 5"}
    assert allowed_urls == {
        f"https://opportunities.example.org/program-{i}/apply" for i in range(1, 5)
    }

    fallback = _fallback_answer(ctx, recommended_ids)
    for i in range(1, 5):
        assert f"African AI Fellowship Cohort {i}" in fallback
    assert "African AI Fellowship Cohort 5" not in fallback


def test_conflicting_and_stale_claims_preserved_under_compaction():
    p, opps, matches, report, plan, discovery = _dense_session(claim_len=160, n_queries=15)
    # Put conflicting and stale claims past index 5 on c1 so Stage 2 priority retention is exercised.
    c1 = opps[0]
    c1.claims = [
        claim(ClaimCategory.DEGREE_LEVEL, "Master's degree " + ("x" * 160)),
        claim(ClaimCategory.FIELD, "Machine Learning " + ("x" * 160)),
        claim(ClaimCategory.FUNDING, "Full funding " + ("x" * 160)),
        claim(ClaimCategory.PROGRAM_DURATION, "24 months " + ("x" * 160)),
        claim(ClaimCategory.STUDY_LOCATION, "Kigali " + ("x" * 160)),
        claim(ClaimCategory.LANGUAGE_REQUIREMENTS, "English " + ("x" * 160)),
        Claim(
            field="citizenship_eligibility",
            value=None,
            status=ClaimStatus.CONFLICTING,
            quote="Africa vs Europe",
            category=ClaimCategory.CITIZENSHIP_ELIGIBILITY,
            evidence_ids=["ev_conf"],
            source_url=c1.source_url,
            note="conflicting values preserved: students from across Africa vs nationals of partner universities",
        ),
        Claim(
            field="deadline",
            value="15 January 2026",
            status=ClaimStatus.STALE,
            quote="15 January 2026",
            category=ClaimCategory.DEADLINE,
            evidence_ids=["ev_stale"],
            source_url=c1.source_url,
            note="old cycle",
        ),
    ]
    c1.conflicts = ["citizenship_eligibility"]
    c1.stale_claims = ["deadline"]

    assert _raw_stage0_len(p, opps, matches, report, plan, discovery) > MAX_CONTEXT_CHARS

    ctx = build_advisor_context(p, opps, matches, report, plan, discovery=discovery)
    body = ctx.split("\n")[2]
    assert len(body) <= MAX_CONTEXT_CHARS
    parsed = json.loads(body)

    v_map = {item["id"]: item for item in parsed["verified_opportunities_2c"]}
    assert "citizenship_eligibility" in v_map["c1"]["conflicts"]
    assert "deadline" in v_map["c1"]["stale_claims"]
    claims_text = "\n".join(v_map["c1"]["claims"])
    assert "citizenship_eligibility=(none) [conflicting]" in claims_text
    assert "conflict-preserved: conflicting values preserved: students from across Africa vs nationals of partner universities" in claims_text
    assert "deadline=15 January 2026 [stale]" in claims_text


def test_extreme_pathological_payload_respects_hard_budget_and_valid_json():
    p, opps, matches, report, plan, discovery = _dense_session(claim_len=1200, n_queries=40)
    assert _raw_stage0_len(p, opps, matches, report, plan, discovery) > 40_000

    # Inject oversized names, URLs, limitations, and focus_opportunity_id.
    for idx, entry in enumerate(report.entries, start=1):
        entry.name = f"Pathological Opportunity {idx} " + ("NameWord " * 120)
        entry.source_url = f"https://extreme.example.org/opp-{idx}/" + ("segment/" * 150)
    report.overview.ordering_basis = "Ordering basis " * 300
    report.overview.limitations = ["Giant limitation " * 200 for _ in range(5)]

    ctx = build_advisor_context(
        p,
        opps,
        matches,
        report,
        plan,
        focus_opportunity_id="c1-" + ("f" * 5_000),
        discovery=discovery,
    )
    body = ctx.split("\n")[2]
    assert len(body) <= MAX_CONTEXT_CHARS

    parsed = json.loads(body)
    entries = parsed["report_2e"]["entries"]
    assert len(entries) == 5
    assert [e["id"] for e in entries] == ["c1", "c2", "c3", "c4", "c5"]
    for idx, entry in enumerate(entries, start=1):
        assert entry["name"].startswith(f"Pathological Opportunity {idx}")
        assert entry["priority_label"]
        assert entry["actionability_status"]
        assert entry["source_url"].startswith(f"https://extreme.example.org/opp-{idx}/")


def test_compaction_is_deterministic():
    p, opps, matches, report, plan, discovery = _dense_session()
    ctx1 = build_advisor_context(p, opps, matches, report, plan, discovery=discovery)
    ctx2 = build_advisor_context(p, opps, matches, report, plan, discovery=discovery)
    assert ctx1 == ctx2


def test_small_normal_session_fast_path_unchanged():
    p, opps, matches, report, plan = build_context_parts()
    discovery = {
        "provenance_version": 1,
        "status": "success",
        "complete": True,
        "provider": {"name": "fake_search", "available": True},
        "fallback_used": False,
        "fallback_provider": None,
        "degraded_reason": "",
        "queries": [{"query_index": 0, "theme": "scholarship:funded", "objective_id": "o1"}],
        "query_runs": [{
            "query_index": 0, "status": "ok", "outcome": "success",
            "error_category": None, "http_status": 200, "retry_count": 0,
            "candidates": 1, "duration_ms": 5,
        }],
        "objectives": [{
            "id": "o1", "horizon": "now", "query_indices": [0],
            "found_candidate_ids": ["c1"], "selected_candidate_ids": ["c1"],
            "excluded_wrong_type_candidate_ids": [],
        }],
        "unsearched_objective_ids": [],
        "unresolved_objective_ids": [],
        "failed_query_indices": [],
        "failed_query_categories": [],
        "selection_statistics": {"excluded_wrong_type": 0},
        "limitations": [],
    }
    ctx = build_advisor_context(p, opps, matches, report, plan, discovery=discovery)
    body = ctx.split("\n")[2]
    assert len(body) <= MAX_CONTEXT_CHARS
    parsed = json.loads(body)
    # Fast path Stage 0 preserves all full blocks untouched.
    for key in (
        "profile_analysis_2a",
        "verified_opportunities_2c",
        "matches_2d",
        "report_2e",
        "action_plan_2f",
        "discovery_2b",
        "recommendation_buckets",
    ):
        assert key in parsed
    assert parsed["matches_2d"][0]["rank_note"] == "order = Phase 2D ranking (authoritative)"
    assert parsed["discovery_2b"]["queries"] == [
        {"query_index": 0, "theme": "scholarship:funded", "objective_id": "o1"}
    ]
    assert len(parsed["discovery_2b"]["query_outcomes"]) == 1
    assert len(parsed["discovery_2b"]["per_objective"]) == 1


def test_stage4_compaction_preserves_guard_fields_and_compact_secondary_blocks():
    p, opps, matches, report, plan, discovery = _dense_session(claim_len=240, n_queries=25)
    # Push Stage 3 over 14,000 chars while keeping Stage 4 comfortably under 14,000.
    discovery["degraded_reason"] = "Provider degraded across regions. " * 120
    ctx = build_advisor_context(p, opps, matches, report, plan, discovery=discovery)
    body = ctx.split("\n")[2]
    assert len(body) <= MAX_CONTEXT_CHARS
    parsed = json.loads(body)

    assert set(parsed["profile_analysis_2a"].keys()) == {"direction", "snapshot"}
    assert len(parsed["report_2e"]["entries"]) == 5
    for entry in parsed["report_2e"]["entries"]:
        for key in (
            "rank", "id", "name", "priority_label", "actionability_status",
            "source_url", "origin", "objective_ids", "alignment", "eligibility",
        ):
            assert key in entry
    assert len(parsed["verified_opportunities_2c"]) == 5
    assert "conflicts" in parsed["verified_opportunities_2c"][0]
    assert len(parsed["matches_2d"]) == 5
    assert "compatibility_score" in parsed["matches_2d"][0]


def test_stage5_giant_bucket_lists_never_exceed_budget():
    p, opps, matches, report, plan, discovery = _dense_session(claim_len=400, n_queries=20)
    base_match = matches[0]
    extra_matches = [
        base_match.model_copy(update={"candidate_id": f"extra-{i}"})
        for i in range(2500)
    ]
    ctx = build_advisor_context(
        p, opps, matches + extra_matches, report, plan,
        focus_opportunity_id="c1-" + ("z" * 10_000),
        discovery=discovery,
    )
    body = ctx.split("\n")[2]
    assert len(body) <= MAX_CONTEXT_CHARS
    parsed = json.loads(body)
    assert "report_2e" in parsed
    entries = parsed["report_2e"]["entries"]
    assert len(entries) == 5
    assert all(e["name"].startswith("African AI Fellowship Cohort ") for e in entries)
    assert all(e["source_url"].startswith("https://opportunities.example.org/") for e in entries)

