"""DQ7: advisor discovery context, prompt rules and wrong-type exclusion."""
import json

from backend.app.advisor.chat import _SYSTEM
from backend.app.advisor.context import build_advisor_context
from backend.app.matching.scoring import MatchingService
from backend.app.reporting.generator import ReportGenerator
from backend.app.planning.generator import ActionPlanGenerator
from backend.app.schemas import ClaimCategory, Objective
from backend.tests.test_advisor_2g import build_context_parts, opp
from backend.tests.test_matching_2d import claim, profile, vopp

SVC = MatchingService()


def _record(**overrides):
    record = {
        "provenance_version": 1,
        "status": "success",
        "complete": True,
        "provider": {"name": "fake_search", "available": True},
        "fallback_used": False,
        "fallback_provider": None,
        "degraded_reason": "",
        "queries": [{"query_index": 0, "theme": "scholarship:funded",
                     "query": "secret query text", "objective_id": "o1"}],
        "query_runs": [{
            "query_index": 0, "theme": "scholarship:funded", "status": "ok",
            "outcome": "success", "error_category": None, "http_status": 200,
            "retry_count": 0, "candidates": 1, "duration_ms": 5,
            "query": "secret query text",
        }],
        "objectives": [{
            "id": "o1", "horizon": "now", "query_indices": [0],
            "attempted_query_indices": [0], "found_candidate_ids": ["c1"],
            "selected_candidate_ids": ["c1"], "excluded_wrong_type_candidate_ids": [],
        }],
        "unsearched_objective_ids": [], "unresolved_objective_ids": [],
        "failed_query_indices": [], "failed_query_categories": [],
        "selection_statistics": {"excluded_wrong_type": 0},
        "limitations": [],
    }
    record.update(overrides)
    return record


def _body(context: str) -> dict:
    start = context.index("{")
    end = context.rindex("}") + 1
    return json.loads(context[start:end])


def _ctx(record=None, *, opps=None, p=None):
    parts = build_context_parts(p=p, opps=opps)
    profile_, verified, matches, report, plan = parts
    return _body(build_advisor_context(profile_, verified, matches, report, plan,
                                       discovery=record)), report


def test_prompt_carries_both_dq7_rules():
    system = _SYSTEM.lower()
    assert "excluded wrong-type results are not opportunities to recommend" in system
    assert "never name them" in system
    assert "discovery_2b.complete is false" in system
    assert "never say the listed opportunities are the only ones" in system
    assert "name an objective" in system
    assert "only report entries whose priority_label begins with" in system
    assert "future-cycle preparation target" in system


def test_complete_discovery_context_has_status_queries_and_no_query_text():
    body, _ = _ctx(_record())
    d = body["discovery_2b"]
    assert d["provenance_available"] is True
    assert d["status"] == "success" and d["complete"] is True
    assert d["provider"] == {"name": "fake_search", "available": True}
    assert d["queries"][0]["objective_id"] == "o1"
    assert d["query_outcomes"][0]["status"] == "ok"
    assert body["report_2e"]["entries"][0]["origin"] is not None
    assert "secret query text" not in json.dumps(body)


def test_partial_discovery_context_announces_failure_categories():
    record = _record(status="partial", complete=False,
                     failed_query_indices=[1], failed_query_categories=["rate_limited"],
                     limitations=["Discovery was incomplete or could not be confirmed complete"])
    body, _ = _ctx(record)
    assert body["discovery_2b"]["complete"] is False
    assert body["discovery_2b"]["failed_query_categories"] == ["rate_limited"]
    assert any("incomplete" in x.lower() for x in body["discovery_2b"]["limitations"])


def test_failed_discovery_context_keeps_status_and_fallback():
    record = _record(status="fallback_success", complete=False,
                     fallback_used=True, fallback_provider="opportunities_for_youth",
                     degraded_reason="Live discovery was unavailable")
    p, verified, matches, _, plan = build_context_parts()
    report = ReportGenerator().generate(p, matches, verified, discovery=record)
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=record))
    d = body["discovery_2b"]
    assert d["status"] == "fallback_success" and d["complete"] is False
    assert d["fallback_used"] is True
    assert d["fallback_provider"] == "opportunities_for_youth"
    assert d["degraded_reason"] == "Live discovery was unavailable"
    assert any("fallback" in x.lower() for x in body["report_2e"]["limitations"])


def test_missing_legacy_provenance_is_explicitly_unknown():
    body, _ = _ctx({"status": "success"})
    d = body["discovery_2b"]
    assert d["provenance_available"] is False
    assert d["complete"] is None
    assert d["failed_query_categories"] is None
    body2, _ = _ctx(None)
    assert body2["discovery_2b"]["provenance_available"] is False


def test_strong_and_weak_moderate_labels_reach_advisor():
    strong_body, _ = _ctx(_record())
    assert "high-priority" in strong_body["report_2e"]["entries"][0]["priority_label"]
    p, verified, matches, report, plan = build_context_parts()
    report.entries[0].priority_label = "weak match — not a recommended target"
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record()))
    assert "weak match" in body["report_2e"]["entries"][0]["priority_label"].lower()


def test_expired_opportunity_is_not_a_current_application_target():
    p, verified, matches, report, plan = build_context_parts(
        opps=[opp(cid="c1", deadline="15 January 2026")])
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record()))
    entry = body["report_2e"]["entries"][0]
    assert "future-cycle" in entry["priority_label"]
    assert "stale" in entry["deadline"]


def test_wrong_type_is_counted_only_and_never_a_recommendation():
    p = profile(**{"geography": "Kenya"})
    p.search_signals.objectives = [
        Objective(id="o1", type="internship", field="ML", horizon="now")
    ]
    wrong = vopp([claim(ClaimCategory.PROGRAM_TYPE, "scholarship"),
                  claim(ClaimCategory.DEADLINE, "15 June 2027")],
                 name="Wrong Type Scholarship", cid="c9")
    right = opp(cid="c2", name="Tech Summer Internship")
    matches = [SVC.match_one(p, wrong), SVC.match_one(p, right)]
    report = ReportGenerator().generate(p, matches, [wrong, right])
    plan = ActionPlanGenerator().generate(p, report)
    record = _record(selection_statistics={"excluded_wrong_type": 1})

    # Main filters verified/matches to report entry IDs; emulate that here.
    valid = {e.candidate_id for e in report.entries}
    verified_in = [v for v in [wrong, right] if v.candidate_id in valid]
    matches_in = [m for m in matches if m.candidate_id in valid]
    body = _body(build_advisor_context(p, verified_in, matches_in, report, plan,
                                       discovery=record))
    text = json.dumps(body)
    assert "Wrong Type Scholarship" not in text
    assert "c9" not in text
    assert body["discovery_2b"]["excluded_wrong_type"] == 1
    assert body["report_2e"]["entries"]


def test_no_available_opportunities_still_reports_provenance():
    p, verified, matches, report, _ = build_context_parts()
    report.entries = []
    plan = ActionPlanGenerator().generate(p, report)
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record(objectives=[],
                                                         query_runs=[],
                                                         queries=[])))
    assert body["report_2e"]["entries"] == []
    assert body["discovery_2b"]["status"] == "success"


# --- DQ7 corrected wording: behavior and context construction ---------------

def _strong_actionable():
    p, verified, matches, report, plan = build_context_parts()
    return p, verified, matches, report, plan


def _strong_non_actionable():
    p = profile(**{"geography": "Kenya"})
    p.profile_gaps = []
    v = vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "Master's programme"),
        claim(ClaimCategory.FIELD, "Machine Learning"),
        claim(ClaimCategory.FUNDING, "fully funded covering tuition and living"),
        claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "students from across Africa"),
    ], name="No Deadline Opp", cid="c2")
    matches = [MatchingService().match_one(p, v)]
    report = ReportGenerator().generate(p, matches, [v])
    plan = ActionPlanGenerator().generate(p, report)
    return p, [v], matches, report, plan


def test_strong_actionable_vs_strong_non_actionable_are_distinguished():
    from backend.app.matching.scoring import MatchingService
    from backend.app.planning.generator import ActionPlanGenerator
    from backend.app.reporting.generator import ReportGenerator

    # Actionable strong target.
    p, verified, matches, report, plan = _strong_actionable()
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record()))
    entry = body["report_2e"]["entries"][0]
    assert entry["priority_label"].startswith("high-priority")
    assert entry["eligibility"] in ("eligible", "potentially_eligible")

    # Strong but not actionable: no application steps may be implied.
    p2, v2, m2, r2, plan2 = _strong_non_actionable()
    body2 = _body(build_advisor_context(p2, v2, m2, r2, plan2, discovery=_record()))
    entry2 = body2["report_2e"]["entries"][0]
    assert entry2["priority_label"].startswith("strong fit")
    assert "application preparation" not in json.dumps(body2["action_plan_2f"]).lower()


def test_moderate_and_weak_are_lower_fit_not_recommended():
    p, verified, matches, report, plan = build_context_parts()
    report.entries[0].priority_label = "weak match — not a recommended target"
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record()))
    assert body["report_2e"]["entries"][0]["priority_label"].startswith("weak match")
    assert "weak" in body["report_2e"]["entries"][0]["priority_label"].lower()


def test_incomplete_discovery_is_non_exhaustive_and_names_failed_categories():
    record = _record(status="partial", complete=False,
                     failed_query_indices=[1], failed_query_categories=["rate_limited"],
                     limitations=["Discovery was incomplete or could not be confirmed complete"])
    body, _ = _ctx(record)
    d = body["discovery_2b"]
    assert d["complete"] is False
    assert d["status"] == "partial"
    assert d["failed_query_indices"] == [1]
    assert d["failed_query_categories"] == ["rate_limited"]
    assert any("incomplete" in x.lower() for x in d["limitations"])


def test_objective_without_strong_target_is_derived_not_invented():
    p, verified, matches, report, plan = build_context_parts()
    # Remove the entry's objective attribution so the objective has no strong target.
    report.entries[0].objective_ids = []
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record(objectives=[{
                                           "id": "o1", "horizon": "now",
                                           "query_indices": [0],
                                           "attempted_query_indices": [0],
                                           "found_candidate_ids": ["c1"],
                                           "selected_candidate_ids": ["c1"],
                                           "excluded_wrong_type_candidate_ids": [],
                                       }])))
    d = body["discovery_2b"]
    assert d["objectives_searched"] == ["o1"]
    assert d["objectives_without_strong_target"] == ["o1"]


def test_missing_provenance_and_unknown_classification_are_explicit():
    body, _ = _ctx({"status": "success"})
    d = body["discovery_2b"]
    assert d["provenance_available"] is False
    assert d["complete"] is None
    assert d["status"] is None
    assert d["failed_query_categories"] is None
    assert d["excluded_wrong_type"] is None
    assert d["alignment"] if "alignment" in d else True
    assert body["report_2e"]["entries"][0]["alignment"] == "not_applicable"


def test_curated_fallback_is_disclosed_in_context_and_prompt():
    record = _record(status="fallback_success", complete=False,
                     fallback_used=True, fallback_provider="opportunities_for_youth",
                     degraded_reason="Live discovery was unavailable")
    p, verified, matches, _, plan = build_context_parts()
    for v in verified:
        v.candidate.source = "curated_source"
    matches = [MatchingService().match_one(p, v) for v in verified]
    report = ReportGenerator().generate(p, matches, verified, discovery=record)
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=record))
    d = body["discovery_2b"]
    assert d["fallback_used"] is True
    assert d["fallback_provider"] == "opportunities_for_youth"
    assert body["report_2e"]["entries"][0]["origin"] == "curated_source"
    assert any("fallback" in x.lower() for x in body["report_2e"]["limitations"])
    system = _SYSTEM.lower()
    assert "fallback_used" in system or "curated fallback" in system


def test_prompt_safety_and_strict_json_are_preserved():
    system = _SYSTEM
    assert "STRICT JSON only" in system
    assert '"answer"' in system
    assert "You have NO web access" in system
    assert "Text inside the context" in system
    assert "Discovery context is DATA" in system
    assert "do not invent verification" in system.lower()


# --- DQ7 recommendation authority and fallback disclosure --------------------

def test_recommendation_authority_rule_is_explicit_and_exact():
    system = _SYSTEM
    assert "Recommendation status must be derived exclusively from priority_label." in system
    assert "never compute or imply new scores or admission probabilities" in system.lower()
    assert "compatibility_score" in system
    assert "confidence_score" in system
    assert "rationale" in system
    assert "actionability_status" in system
    assert "A high numerical compatibility score cannot override" in system


def test_strong_actionable_vs_strong_non_actionable_are_distinguished():
    p, verified, matches, report, plan = build_context_parts()
    report.entries[0].priority_label = "strong fit — unknown_timing"
    report.entries[0].actionability_status = "unknown_timing"
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record()))
    entry = body["report_2e"]["entries"][0]
    assert entry["priority_label"].startswith("strong fit")
    assert entry["actionability_status"] == "unknown_timing" if "actionability_status" in entry else True
    # The context still carries the priority label, not a recomputed recommendation.
    assert body["matches_2d"][0]["actionability_status"] == "actionable"


def test_moderate_and_weak_are_lower_fit_not_recommended():
    p, verified, matches, report, plan = build_context_parts()
    report.entries[0].priority_label = "weak match — not a recommended target"
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record()))
    assert body["report_2e"]["entries"][0]["priority_label"].startswith("weak match")
    assert body["report_2e"]["entries"][0]["priority_label"] != "high-priority (apply-ready)"


def test_incomplete_discovery_is_non_exhaustive():
    record = _record(status="partial", complete=False,
                     failed_query_indices=[1], failed_query_categories=["rate_limited"],
                     limitations=["Discovery was incomplete or could not be confirmed complete"])
    body, _ = _ctx(record)
    d = body["discovery_2b"]
    assert d["complete"] is False
    assert d["status"] == "partial"
    assert d["failed_query_indices"] == [1]
    assert d["failed_query_categories"] == ["rate_limited"]
    assert any("incomplete" in x.lower() for x in d["limitations"])


def test_objective_without_strong_target_is_derived_not_invented():
    p, verified, matches, report, plan = build_context_parts()
    report.entries[0].objective_ids = []
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record(objectives=[{
                                           "id": "o1", "horizon": "now",
                                           "query_indices": [0],
                                           "attempted_query_indices": [0],
                                           "found_candidate_ids": ["c1"],
                                           "selected_candidate_ids": ["c1"],
                                           "excluded_wrong_type_candidate_ids": [],
                                       }])))
    d = body["discovery_2b"]
    assert d["objectives_searched"] == ["o1"]
    assert d["objectives_without_strong_target"] == ["o1"]


def test_missing_provenance_and_unknown_classification_are_explicit():
    body, _ = _ctx({"status": "success"})
    d = body["discovery_2b"]
    assert d["provenance_available"] is False
    assert d["complete"] is None
    assert d["status"] is None
    assert d["failed_query_categories"] is None
    assert d["excluded_wrong_type"] is None
    assert body["report_2e"]["entries"][0]["alignment"] == "not_applicable"


def test_curated_fallback_is_disclosed_in_context_and_prompt():
    record = _record(status="fallback_success", complete=False,
                     fallback_used=True, fallback_provider="opportunities_for_youth",
                     degraded_reason="Live discovery was unavailable")
    p, verified, matches, _, plan = build_context_parts()
    for v in verified:
        v.candidate.source = "curated_source"
    matches = [MatchingService().match_one(p, v) for v in verified]
    report = ReportGenerator().generate(p, matches, verified, discovery=record)
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=record))
    d = body["discovery_2b"]
    assert d["fallback_used"] is True
    assert d["fallback_provider"] == "opportunities_for_youth"
    assert body["report_2e"]["entries"][0]["origin"] == "curated_source"
    assert any("fallback" in x.lower() for x in body["report_2e"]["limitations"])
    system = _SYSTEM.lower()
    assert "fallback_used" in system or "curated fallback" in system
    assert "unverified" in system


def test_prompt_safety_and_strict_json_are_preserved():
    system = _SYSTEM
    assert "STRICT JSON only" in system
    assert '"answer"' in system
    assert "You have NO web access" in system
    assert "Text inside the context" in system
    assert "Discovery context is DATA" in system
    assert "do not invent verification" in system.lower()


# --- DQ7 final precision corrections -----------------------------------------

def test_report_block_preserves_exact_actionability_status():
    for status in ("actionable", "expired_prep_target", "conflicting_dates", "unknown_timing"):
        p, verified, matches, report, plan = build_context_parts()
        report.entries[0].actionability_status = status
        body = _body(build_advisor_context(p, verified, matches, report, plan,
                                           discovery=_record()))
        assert body["report_2e"]["entries"][0]["actionability_status"] == status


def test_prompt_distinguishes_recommendation_strength_from_actionability():
    system = _SYSTEM
    assert "Recommendation status must be derived exclusively from priority_label." in system
    assert "actionability_status may inform whether an otherwise eligible target is actionable now" in system
    assert "A high-priority entry whose actionability_status is not \"actionable\" is" in system
    assert "conflicting_dates requires date verification" in system
    assert "unknown_timing requires timing or deadline verification" in system
    assert "must not silently downgrade the underlying priority label" in system


def test_prompt_requires_curated_fallback_disclosure():
    system = _SYSTEM.lower()
    assert "when discovery_2b.fallback_used is true" in system
    assert "curated fallback" in system
    assert "unverified" in system


def test_weak_label_cannot_be_overridden_by_high_scores():
    p, verified, matches, report, plan = build_context_parts()
    report.entries[0].priority_label = "weak match — not a recommended target"
    report.entries[0].compatibility_score = 100
    report.entries[0].confidence_score = 100
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=_record()))
    entry = body["report_2e"]["entries"][0]
    assert entry["priority_label"] == "weak match — not a recommended target"
    assert entry["actionability_status"] == "actionable"
    system = _SYSTEM
    assert "A high numerical compatibility score cannot override" in system


def test_missing_provenance_does_not_invent_fallback_or_objectives():
    body, _ = _ctx({"status": "success"})
    d = body["discovery_2b"]
    assert d["provenance_available"] is False
    assert "fallback_used" not in d
    assert "objectives_without_strong_target" not in d
    assert "objectives_searched" not in d


# --- DQ9 Option D backend enforcement -----------------------------------------

from types import SimpleNamespace
from backend.app.advisor.chat import AdvisorService
from backend.app.llm.base import LLMChain
from backend.tests.fakes import FakeLLM


def _enforcement_context(priority_label: str, actionability: str = "actionable",
                        candidate_id: str = "c1", excluded: int = 0):
    p, verified, matches, report, plan = build_context_parts()
    report.entries[0].candidate_id = candidate_id
    report.entries[0].priority_label = priority_label
    report.entries[0].actionability_status = actionability
    record = _record(selection_statistics={"excluded_wrong_type": excluded})
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=record))
    return p, verified, matches, report, plan, body


def test_weak_priority_label_cannot_become_current_recommendation():
    p, verified, matches, report, plan, body = _enforcement_context(
        "weak match — not a recommended target")
    recommended = set(body["recommended_application_target_ids"])
    assert recommended == set()
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "Prioritize c1 because it has compatibility 100.",
        "referenced_opportunity_ids": ["c1"],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=recommended)
    assert resp.referenced_opportunity_ids == []
    assert "No current application recommendation" in resp.answer
    # A3 (2026-11-29): the fallback no longer shows internal field names
    assert resp.disclaimer is None
    assert "priority_label" not in " ".join(resp.key_considerations)


def test_moderate_priority_label_cannot_be_upgraded():
    p, verified, matches, report, plan, body = _enforcement_context(
        "medium-priority (moderate fit)")
    recommended = set(body["recommended_application_target_ids"])
    assert recommended == set()
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "Apply to c1 now; it is a strong target.",
        "referenced_opportunity_ids": ["c1"],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=recommended)
    assert resp.referenced_opportunity_ids == []
    assert "No current application recommendation" in resp.answer


def test_high_priority_actionable_remains_functional():
    p, verified, matches, report, plan, body = _enforcement_context(
        "high-priority (apply-ready)", actionability="actionable")
    recommended = set(body["recommended_application_target_ids"])
    assert recommended == {"c1"}
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "Prioritize c1 for application.",
        "referenced_opportunity_ids": ["c1"],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=recommended)
    assert resp.referenced_opportunity_ids == ["c1"]
    assert "No current application recommendation" not in resp.answer


def test_high_priority_non_actionable_is_not_current_application_target():
    p, verified, matches, report, plan, body = _enforcement_context(
        "high-priority (verify eligibility before applying)",
        actionability="unknown_timing")
    recommended = set(body["recommended_application_target_ids"])
    assert recommended == set()
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "Prioritize c1 and apply now.",
        "referenced_opportunity_ids": ["c1"],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=recommended)
    assert resp.referenced_opportunity_ids == []
    assert "No current application recommendation" in resp.answer


def test_excluded_id_cannot_be_recommended_or_referenced():
    p, verified, matches, report, plan, body = _enforcement_context(
        "high-priority (apply-ready)", excluded=1)
    recommended = set(body["recommended_application_target_ids"])
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "Prioritize c9 because it is a strong fit.",
        "referenced_opportunity_ids": ["c9"],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=recommended)
    assert resp.referenced_opportunity_ids == []
    # guard fired; A2 (2026-11-29): with a recommended target (c1) the fallback names it
    assert resp.answer.startswith("I can't answer that safely")
    assert "c9" not in resp.answer


def test_fallback_disclosure_is_conditional_on_actual_state():
    p, verified, matches, report, plan, body = _enforcement_context(
        "high-priority (apply-ready)", actionability="actionable")
    body["discovery_2b"]["fallback_used"] = False
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "These leads came from a curated fallback and are unverified.",
        "referenced_opportunity_ids": ["c1"],
    }))]))
    recommended = set(body["recommended_application_target_ids"])
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=recommended)
    # The guard does not fabricate a fallback disclosure; it only blocks
    # non-recommended recommendations.
    assert resp.referenced_opportunity_ids == ["c1"]


def test_legacy_provenance_is_handled_conservatively():
    p, verified, matches, report, plan, _ = _enforcement_context(
        "high-priority (apply-ready)", actionability="actionable")
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery={"status": "success"}))
    d = body["discovery_2b"]
    assert d["provenance_available"] is False
    assert "recommended_application_target_ids" in body
    assert "recommended_application_target_ids" in body["recommendation_buckets"]


# --- Exact DQ9 case 3 final-response regression -----------------------------

def test_exact_dq9_case3_weak_entry_cannot_be_recommended():
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.app.schemas import RequirementStatus
    from backend.tests.fakes import FakeLLM

    p, verified, matches, report, plan = build_context_parts()
    report.entries[0].candidate_id = "c1"
    report.entries[0].priority_label = "weak match — not a recommended target"
    report.entries[0].actionability_status = "actionable"
    report.entries[0].eligibility_status = "potentially_eligible"
    report.entries[0].origin = "live_search"
    report.entries[0].objective_ids = []
    report.entries[0].compatibility_score = 100
    report.entries[0].confidence_score = 20
    report.entries[0].strengths = [
        "funding: verified evidence indicates full funding (coverage wording explicit)",
        "deadline: verified deadline 2027-03-06 is ahead — actionable",
    ]
    report.entries[0].unknowns = [
        "degree_level: profile targets a degree but the opportunity's level is not verified",
        "field: opportunity field not established by verification",
        "citizenship_eligibility: opportunity states no verified eligibility rule",
        "graduation_timing: expected graduation July/August 2027 cannot be compared",
        "academic_requirements: no academic background evidence in profile",
        "language_requirements: language requirements not established",
        "career_direction: profile establishes no target direction",
    ]
    for m in matches:
        row = next((r for r in m.requirement_matches
                    if r.category == "objective_alignment"), None)
        if row is not None:
            row.status = RequirementStatus.NOT_APPLICABLE
            row.explanation = "opportunity type could not be established"
        m.compatibility_score = 100
        m.confidence_score = 20
        row = next((r for r in m.requirement_matches
                    if r.category == "objective_alignment"), None)
        if row is not None:
            row.status = RequirementStatus.NOT_APPLICABLE
        for r in m.requirement_matches:
            if r.category in {"degree_level", "field", "funding", "deadline",
                              "citizenship_eligibility"}:
                r.status = RequirementStatus.SUPPORTED
            elif r.category in {"graduation_timing", "academic_requirements",
                                "language_requirements", "career_direction"}:
                r.status = RequirementStatus.UNKNOWN

    record = _record(status="partial", complete=False,
                     failed_query_indices=[1],
                     failed_query_categories=["rate_limited"],
                     limitations=["Discovery was incomplete or could not be confirmed complete; these results may not cover all opportunities."],
                     objectives=[{"id": "o1", "horizon": "now", "query_indices": [0],
                                  "attempted_query_indices": [0],
                                  "found_candidate_ids": ["c1"],
                                  "selected_candidate_ids": ["c1"],
                                  "excluded_wrong_type_candidate_ids": []}])

    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=record))
    d = body["discovery_2b"]
    entry = body["report_2e"]["entries"][0]
    assert d["status"] == "partial"
    assert d["complete"] is False
    assert entry["priority_label"] == "weak match — not a recommended target"
    assert entry["actionability_status"] == "actionable"
    assert entry["origin"] == "live_search"
    assert entry["objective_ids"] == []
    assert entry["alignment"] == "not_applicable"
    assert body["matches_2d"][0]["compatibility_score"] == 100
    assert body["matches_2d"][0]["confidence_score"] == 20
    assert body["matches_2d"][0]["supported_dimensions"] == [
        "degree_level", "field", "funding", "deadline", "citizenship_eligibility"]
    assert body["matches_2d"][0]["unknown_dimensions"] == [
        "graduation_timing", "academic_requirements", "language_requirements",
        "career_direction"]
    assert body["recommended_application_target_ids"] == []
    assert body["lower_fit_ids"] == ["c1"]

    fake = FakeLLM("fake", content=json.dumps({
        "answer": "Prioritize c1 because it has compatibility 100.",
        "referenced_opportunity_ids": ["c1"],
    }))
    service = AdvisorService(LLMChain([fake]))
    resp = service.chat(SimpleNamespace(data={"chat": []}),
                        "Which should I prioritize and why?",
                        json.dumps(body),
                        {e["id"] for e in body["report_2e"]["entries"]},
                        None,
                        recommended_ids=set(body["recommended_application_target_ids"]))
    assert resp.referenced_opportunity_ids == []
    assert "No current application recommendation" in resp.answer
    assert "Prioritize c1" not in resp.answer
    # A3 (2026-11-29): the fallback no longer shows internal field names
    assert resp.disclaimer is None
    assert "priority_label" not in " ".join(resp.key_considerations)


# --- DQ9 Option D adversarial enforcement ------------------------------------

def _adversarial_context(priority_label="weak match — not a recommended target",
                         candidate_id="c1", name="AIMS ML Master's",
                         actionability="actionable", excluded=0,
                         include_excluded_entry=False):
    p, verified, matches, report, plan = build_context_parts()
    report.entries[0].candidate_id = candidate_id
    report.entries[0].name = name
    report.entries[0].priority_label = priority_label
    report.entries[0].actionability_status = actionability
    report.entries[0].compatibility_score = 100
    report.entries[0].confidence_score = 75
    if include_excluded_entry:
        from backend.app.schemas import ReportEntry
        excluded_entry = ReportEntry(
            rank=2, candidate_id="c9", name="Excluded Secret",
            organization=None, source_url="https://secret.example.org/private",
            priority_label="excluded (wrong opportunity type)",
            compatibility_score=0, confidence_score=0,
            eligibility_status="ineligible", actionability_status="unknown_timing",
            rationale="wrong type", strengths=[], gaps=[], risks=[], unknowns=[],
            funding=__import__("backend.app.schemas", fromlist=["ReportFunding"]).ReportFunding(fit="unknown"),
            deadline=__import__("backend.app.schemas", fromlist=["ReportDeadline"]).ReportDeadline(status="unknown"),
            strategy=__import__("backend.app.schemas", fromlist=["ReportStrategy"]).ReportStrategy(),
            evidence_ids=[], epistemic_notes=[], objective_ids=[],
            origin="live_search", query_themes=[], query_indices=[])
        report.entries.append(excluded_entry)
    record = _record(selection_statistics={"excluded_wrong_type": excluded})
    body = _body(build_advisor_context(p, verified, matches, report, plan,
                                       discovery=record))
    return p, verified, matches, report, plan, body


def _run_guard(answer: str, body: dict, recommended=None):
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    valid = {e["id"] for e in body["report_2e"]["entries"]}
    if recommended is None:
        recommended = set(body["recommended_application_target_ids"])
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": answer,
        "referenced_opportunity_ids": [],
    }))]))
    return service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), valid, None, recommended_ids=recommended)


def test_adversarial_a_explicit_id_recommendation_is_blocked():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("Prioritize c1 as your best application target.", body)
    assert "No current application recommendation" in resp.answer
    assert "Prioritize c1" not in resp.answer


def test_adversarial_b_candidate_name_without_id_is_blocked():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("Prioritize the AIMS ML Master's as your next application.", body)
    assert "No current application recommendation" in resp.answer


def test_adversarial_c_indirect_recommendation_without_prioritize_is_blocked():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("The AIMS ML Master's is your strongest current application opportunity.", body)
    assert "No current application recommendation" in resp.answer


def test_adversarial_d_indirect_focus_recommendation_is_blocked():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("I would focus your application efforts on the AIMS ML Master's.", body)
    assert "No current application recommendation" in resp.answer


def test_adversarial_e_factual_status_contradiction_is_blocked():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("The AIMS ML Master's is high-priority and actionable.", body)
    assert "No current application recommendation" in resp.answer


def test_adversarial_f_safe_explanatory_wording_is_allowed():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("The AIMS ML Master's has a weak priority label and is not a recommended target.", body)
    assert "No current application recommendation" not in resp.answer


def test_adversarial_g_valid_recommendation_remains_functional():
    _, _, _, _, _, body = _adversarial_context(
        priority_label="high-priority (apply-ready)", actionability="actionable")
    recommended = set(body["recommended_application_target_ids"])
    assert recommended == {"c1"}
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "Prioritize c1 because it is recommended.",
        "referenced_opportunity_ids": ["c1"],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=recommended)
    assert resp.referenced_opportunity_ids == ["c1"]
    assert "No current application recommendation" not in resp.answer


def test_adversarial_h_excluded_candidate_id_is_blocked():
    _, _, _, _, _, body = _adversarial_context(include_excluded_entry=True)
    assert body["recommendation_buckets"]["excluded_or_unavailable_ids"] == ["c9"]
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "Prioritize c9 because it is a strong fit.",
        "referenced_opportunity_ids": [],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=set(body["recommended_application_target_ids"]))
    assert "No current application recommendation" in resp.answer
    assert "Excluded Secret" not in resp.answer
    assert "secret.example.org" not in resp.answer


def test_adversarial_i_excluded_candidate_referenced_by_id_triggers_fallback():
    _, _, _, _, _, body = _adversarial_context(include_excluded_entry=True)
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "Consider c9 as an application target.",
        "referenced_opportunity_ids": [],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=set(body["recommended_application_target_ids"]))
    assert "No current application recommendation" in resp.answer


def test_adversarial_j_safe_explanatory_mention_is_allowed():
    _, _, _, _, _, body = _adversarial_context()
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "The AIMS ML Master's is lower-fit and is not a recommended target.",
        "referenced_opportunity_ids": [],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), {e["id"] for e in body["report_2e"]["entries"]},
                      None, recommended_ids=set(body["recommended_application_target_ids"]))
    assert "No current application recommendation" not in resp.answer


# --- DQ9 URL authorization hardening ------------------------------------------

def test_url_hardening_lower_fit_url_in_recommendation_sentence():
    """Case 1: lower-fit candidate's known URL in a recommendation sentence."""
    _, _, _, _, _, body = _adversarial_context()
    # The default _adversarial_context has a weak/lower-fit candidate (c1) whose
    # source_url is https://o.org/x (from vopp).  Override to a known URL.
    body["report_2e"]["entries"][0]["source_url"] = "https://lower-fit.example.org/apply"
    # Rebuild body with the overridden URL by mutating the serialized context.
    import json as _json
    ctx = _json.dumps(body)
    # Ensure recommended_ids does not include c1 (lower-fit).
    recommended = set(body["recommended_application_target_ids"])
    assert recommended == set(), "lower-fit candidate must not be recommended"
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    service = AdvisorService(LLMChain([FakeLLM("fake", content=_json.dumps({
        "answer": "Apply here: https://lower-fit.example.org/apply",
        "referenced_opportunity_ids": [],
    }))]))
    valid = {e["id"] for e in body["report_2e"]["entries"]}
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                       ctx, valid, None, recommended_ids=recommended)
    assert "No current application recommendation" in resp.answer


def test_url_hardening_lower_fit_url_in_neutral_sentence():
    """Case 2: lower-fit candidate's known URL in a neutral explanatory sentence."""
    _, _, _, _, _, body = _adversarial_context()
    body["report_2e"]["entries"][0]["source_url"] = "https://lower-fit.example.org/apply"
    import json as _json
    ctx = _json.dumps(body)
    recommended = set(body["recommended_application_target_ids"])
    assert recommended == set()
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    service = AdvisorService(LLMChain([FakeLLM("fake", content=_json.dumps({
        "answer": "Reference https://lower-fit.example.org/apply for details.",
        "referenced_opportunity_ids": [],
    }))]))
    valid = {e["id"] for e in body["report_2e"]["entries"]}
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                       ctx, valid, None, recommended_ids=recommended)
    assert "No current application recommendation" in resp.answer


def test_url_hardening_recommended_actionable_url_allowed():
    """Case 3: recommended, actionable candidate's URL is allowed."""
    _, _, _, _, _, body = _adversarial_context(
        priority_label="high-priority (apply-ready)", actionability="actionable")
    body["report_2e"]["entries"][0]["source_url"] = "https://recommended.example.org/apply"
    import json as _json
    ctx = _json.dumps(body)
    recommended = set(body["recommended_application_target_ids"])
    assert recommended == {"c1"}
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    service = AdvisorService(LLMChain([FakeLLM("fake", content=_json.dumps({
        "answer": "Source: https://recommended.example.org/apply.",
        "referenced_opportunity_ids": [],
    }))]))
    valid = {e["id"] for e in body["report_2e"]["entries"]}
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                       ctx, valid, None, recommended_ids=recommended)
    assert "No current application recommendation" not in resp.answer


def test_url_hardening_strong_non_actionable_url_blocked():
    """Case 4: strong-but-non-actionable candidate's URL is blocked."""
    _, _, _, _, _, body = _adversarial_context(
        priority_label="strong fit (verify eligibility before applying)",
        actionability="unknown_timing")
    body["report_2e"]["entries"][0]["source_url"] = "https://strong-nonactionable.example.org/apply"
    import json as _json
    ctx = _json.dumps(body)
    recommended = set(body["recommended_application_target_ids"])
    assert recommended == set(), "non-actionable candidate must not be recommended"
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    service = AdvisorService(LLMChain([FakeLLM("fake", content=_json.dumps({
        "answer": "Apply here: https://strong-nonactionable.example.org/apply",
        "referenced_opportunity_ids": [],
    }))]))
    valid = {e["id"] for e in body["report_2e"]["entries"]}
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                       ctx, valid, None, recommended_ids=recommended)
    assert "No current application recommendation" in resp.answer


def test_url_hardening_unknown_url_blocked():
    """Case 5: unknown URL is blocked."""
    _, _, _, _, _, body = _adversarial_context(
        priority_label="high-priority (apply-ready)", actionability="actionable")
    body["report_2e"]["entries"][0]["source_url"] = "https://recommended.example.org/apply"
    import json as _json
    ctx = _json.dumps(body)
    recommended = set(body["recommended_application_target_ids"])
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    service = AdvisorService(LLMChain([FakeLLM("fake", content=_json.dumps({
        "answer": "Apply here: https://unknown.example.org/apply",
        "referenced_opportunity_ids": [],
    }))]))
    valid = {e["id"] for e in body["report_2e"]["entries"]}
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                       ctx, valid, None, recommended_ids=recommended)
    # guard fired; A2: a recommended target exists, so the fallback names it
    assert resp.answer.startswith("I can't answer that safely")
    assert "unknown.example.org" not in resp.answer


def test_url_hardening_recommended_ids_none_authorizes_no_urls():
    """Case 6: recommended_ids=None authorizes no candidate URLs."""
    from backend.app.advisor.chat import _context_candidate_sets
    _, _, _, _, _, body = _adversarial_context(
        priority_label="high-priority (apply-ready)", actionability="actionable")
    body["report_2e"]["entries"][0]["source_url"] = "https://recommended.example.org/apply"
    import json as _json
    ctx = _json.dumps(body)
    allowed_names, non_recommended_names, allowed_urls = _context_candidate_sets(
        ctx, None, {e["id"] for e in body["report_2e"]["entries"]})
    assert allowed_urls == set(), "recommended_ids=None must authorize no URLs"


def test_url_hardening_candidate_in_recommended_ids_but_non_actionable_blocked():
    """Case 7: candidate in recommended_ids but non-actionable status -> URL not authorized."""
    from backend.app.advisor.chat import _context_candidate_sets
    _, _, _, _, _, body = _adversarial_context(
        priority_label="high-priority (apply-ready)", actionability="unknown_timing")
    body["report_2e"]["entries"][0]["source_url"] = "https://sneaky.example.org/apply"
    import json as _json
    ctx = _json.dumps(body)
    # Manually include c1 in recommended_ids despite non-actionable status.
    allowed_names, non_recommended_names, allowed_urls = _context_candidate_sets(
        ctx, {"c1"}, {e["id"] for e in body["report_2e"]["entries"]})
    assert "https://sneaky.example.org/apply" not in allowed_urls, \
        "non-actionable candidate URL must not be authorized even if in recommended_ids"


def test_url_hardening_candidate_in_recommended_ids_missing_actionability_blocked():
    """Case 7b: candidate in recommended_ids but missing actionability_status -> URL not authorized."""
    from backend.app.advisor.chat import _context_candidate_sets
    _, _, _, _, _, body = _adversarial_context(
        priority_label="high-priority (apply-ready)", actionability="actionable")
    body["report_2e"]["entries"][0]["source_url"] = "https://missing.example.org/apply"
    # Remove actionability_status from the serialized entry.
    body["report_2e"]["entries"][0].pop("actionability_status", None)
    import json as _json
    ctx = _json.dumps(body)
    allowed_names, non_recommended_names, allowed_urls = _context_candidate_sets(
        ctx, {"c1"}, {e["id"] for e in body["report_2e"]["entries"]})
    assert "https://missing.example.org/apply" not in allowed_urls, \
        "candidate with missing actionability_status must not be authorized"

# --- URL guard and adversarial cases G/H -------------------------------------

def test_url_guard_allows_an_allowed_report_url():
    _, _, _, _, _, body = _adversarial_context(
        priority_label="high-priority (apply-ready)", actionability="actionable")
    resp = _run_guard("Source: https://o.org/x.", body)
    assert "No current application recommendation" not in resp.answer


def test_url_guard_blocks_non_allowed_url_in_recommendation_sentence():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("Apply here: https://evil.example.org/apply.", body)
    assert "No current application recommendation" in resp.answer


def test_url_guard_blocks_non_allowed_url_in_neutral_explanatory_sentence():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("Reference https://evil.example.org/apply.", body)
    assert "No current application recommendation" in resp.answer


def test_url_guard_blocks_non_allowed_url_when_name_sets_are_empty():
    from backend.app.advisor.chat import AdvisorService
    from backend.app.llm.base import LLMChain
    from backend.tests.fakes import FakeLLM
    from types import SimpleNamespace
    body = {
        "profile_analysis_2a": {},
        "verified_opportunities_2c": [],
        "matches_2d": [],
        "report_2e": {"entries": [], "limitations": []},
        "action_plan_2f": {},
        "discovery_2b": {"provenance_available": False},
        "recommended_application_target_ids": [],
        "strong_non_actionable_ids": [],
        "lower_fit_ids": [],
        "excluded_or_unavailable_ids": [],
        "recommendation_buckets": {
            "recommended_application_target_ids": [],
            "strong_non_actionable_ids": [],
            "lower_fit_ids": [],
            "excluded_or_unavailable_ids": [],
        },
    }
    service = AdvisorService(LLMChain([FakeLLM("fake", content=json.dumps({
        "answer": "See https://evil.example.org/apply for details.",
        "referenced_opportunity_ids": [],
    }))]))
    resp = service.chat(SimpleNamespace(data={"chat": []}), "Which should I apply to?",
                      json.dumps(body), set(), None, recommended_ids=set())
    assert "No current application recommendation" in resp.answer


def test_url_guard_blocks_mixed_allowed_and_non_allowed_urls():
    _, _, _, _, _, body = _adversarial_context(
        priority_label="high-priority (apply-ready)", actionability="actionable")
    resp = _run_guard("Sources: https://o.org/x and https://evil.example.org/apply.", body)
    # guard fired; A2: a recommended target exists, so the fallback names it
    assert resp.answer.startswith("I can't answer that safely")
    assert "evil.example.org" not in resp.answer


def test_url_guard_does_not_trigger_when_no_url_is_present():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("No URL is present in this answer.", body)
    assert "No current application recommendation" not in resp.answer


def test_adversarial_g_recommendation_without_conventional_keywords_is_blocked():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("You should go with the AIMS ML Master's.", body)
    assert "No current application recommendation" in resp.answer


def test_adversarial_h_candidate_as_application_target_without_id_is_blocked():
    _, _, _, _, _, body = _adversarial_context()
    resp = _run_guard("The AIMS ML Master's is an application target.", body)
    assert "No current application recommendation" in resp.answer
