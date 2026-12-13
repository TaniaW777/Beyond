"""Phase 2F tests: action-plan contract, epistemic boundaries, determinism, API."""
import pytest

from backend.app.advisor.context import build_advisor_context
from backend.app.matching.scoring import MatchingService
from backend.app.planning.generator import ActionPlanGenerator
from backend.app.reporting.generator import ReportGenerator
from backend.app.schemas import (ActionPriority, ClaimCategory, Objective,
                                 OpportunityReport, ProfileGap, ProfileUncertainty)
from backend.tests.test_matching_2d import claim, profile, vopp

SVC = MatchingService()
GEN = ActionPlanGenerator()


def opp(cid="c1", deadline="15 January 2027", name="AIMS ML Master's"):
    return vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "Master's programme"),
        claim(ClaimCategory.FIELD, "Machine Learning"),
        claim(ClaimCategory.FUNDING, "fully funded covering tuition and living"),
        claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "students from across Africa"),
        claim(ClaimCategory.DEADLINE, deadline),
    ], name=name, cid=cid)


def plan_for(p=None, opps=None):
    p = p or profile(**{"geography": "Kenya"})
    p.profile_gaps = [ProfileGap(area="research/publications",
                                 why_it_matters="funded programs favor research output",
                                 severity="high")]
    opps = opps or [opp()]
    matches = [SVC.match_one(p, o) for o in opps]
    rep = ReportGenerator().generate(p, matches, opps)
    return GEN.generate(p, rep), rep


# --- contract + determinism ----------------------------------------------------

def test_contract_all_sections_present():
    plan, _ = plan_for()
    assert plan.overview.n_priority_opportunities == 1
    assert "NOT official" in plan.overview.advice_disclaimer
    assert plan.immediate_priorities and plan.thirty_day and plan.three_to_six_month
    assert plan.application_preparation and plan.gap_actions
    assert plan.positioning and plan.success_metrics
    assert plan.opportunity_next_steps and plan.verification_reminders


def test_identical_inputs_identical_plan():
    plan1, _ = plan_for()
    plan2, _ = plan_for()
    d1 = plan1.model_dump(exclude={"generated_at": True})
    d2 = plan2.model_dump(exclude={"generated_at": True})
    assert d1 == d2


def test_action_priorities_deterministic_and_ordered():
    plan, _ = plan_for(p=profile(**{"geography": "Kenya"}), opps=[
        opp(cid="c1", deadline="15 January 2027"),      # actionable -> critical
        opp(cid="c2", deadline="15 January 2026", name="Stale Opp")])  # stale -> high/medium
    order = {ActionPriority.CRITICAL: 0, ActionPriority.HIGH: 1,
             ActionPriority.MEDIUM: 2, ActionPriority.LOW: 3}
    prios = [order[a.priority] for a in plan.immediate_priorities]
    assert prios == sorted(prios)


def test_2d_ranking_preserved_no_new_score():
    p = profile(**{"geography": "Kenya"})
    opps = [opp(cid="c1"), opp(cid="c2", deadline="15 January 2026", name="Stale")]
    matches = [SVC.match_one(p, o) for o in opps]
    rep = ReportGenerator().generate(p, matches, opps)
    plan = GEN.generate(p, rep)
    assert [s.name for s in plan.opportunity_next_steps] == \
           [e.name for e in rep.entries]           # report (=2D) order untouched
    # no score fields exist on plan actions at all — nothing recomputed
    assert not hasattr(plan, "compatibility_score")


# --- epistemic boundaries --------------------------------------------------------

def test_stale_deadline_gives_cycle_verification_not_future_date():
    plan, _ = plan_for(opps=[opp(deadline="Deadline 15 January 2026")])
    all_text = str(plan.model_dump())
    assert "Monitor the official page" in all_text
    # deadline-driven text must never gain a future date the evidence lacks
    deadline_lines = ([s for s in plan.opportunity_next_steps[0].steps] +
                      [a.action for a in plan.immediate_priorities
                       if "cycle" in a.action.lower() or "deadline" in a.action.lower()] +
                      [r.action for r in plan.verification_reminders])
    assert not any("2027" in line for line in deadline_lines)  # no invented next-cycle date


def test_actionable_deadline_is_critical():
    plan, _ = plan_for(opps=[opp(deadline="Applications close 15 June 2027")])
    assert any(a.priority == ActionPriority.CRITICAL and "application preparation"
               in a.action.lower() for a in plan.immediate_priorities)


def test_unknowns_become_verification_actions_not_deficiencies():
    plan, _ = plan_for(p=profile())               # no country -> eligibility unknown
    reminders = str(plan.verification_reminders)
    assert "could not be verified" in reminders
    assert "not eligible" not in reminders.lower() and "deficien" not in reminders.lower()
    gap_kinds = {g.kind for g in plan.gap_actions}
    assert "unknown" in gap_kinds


def test_contradicted_requirement_gets_remediation_action():
    p = profile(**{"geography": "Germany"})
    excluded = vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "Master's programme"),
        claim(ClaimCategory.FIELD, "Machine Learning"),
        claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY,
              "only citizens of Kenya, Uganda and Tanzania"),
        claim(ClaimCategory.DEADLINE, "15 June 2027")], name="Excluded Opp", cid="c1")
    plan, _ = plan_for(p=p, opps=[excluded])
    contra = [g for g in plan.gap_actions if g.kind == "contradicted"]
    assert contra and "confirm the official" in contra[0].action.lower()


def test_verified_funding_never_expanded():
    plan, rep = plan_for()
    # plan must not restate funding coverage beyond what the report said
    plan_text = str(plan.model_dump())
    assert "covers tuition, accommodation, travel and living expenses" not in plan_text


def test_preparation_items_distinguish_advice_from_requirements():
    plan, _ = plan_for()
    for item in plan.application_preparation:
        # nothing in our fixtures verified official document requirements
        assert item.official_requirement is False
        assert item.status == "recommended_preparation"


def test_skills_connected_to_actual_gaps():
    plan, _ = plan_for()      # profile gap = research/publications
    assert plan.skill_development
    for s in plan.skill_development:
        assert "profile gap" in s.connected_to.lower()


def test_portfolio_grounded_in_profile():
    plan, _ = plan_for()
    assert plan.portfolio
    research = [pa for pa in plan.portfolio if pa.related_gap]
    assert research and "research" in research[0].related_gap.lower()


def test_networking_never_fabricates_people():
    plan, _ = plan_for()
    text = str(plan.model_dump())
    assert "Identify 3 alumni" in text or "alumni" in text.lower()
    assert "Prof." not in text                    # no invented names
    assert "names not known to Beyond" in text    # explicit honesty


def test_positioning_evidence_based():
    plan, _ = plan_for()
    assert "passionate" not in plan.positioning.lower()
    assert "hardworking" not in plan.positioning.lower()
    assert plan.positioning.startswith("Position on concrete evidence")


def test_metrics_are_process_readiness_not_outcomes():
    plan, _ = plan_for()
    text = " ".join(m.metric for m in plan.success_metrics).lower()
    assert "resolved" in text and "completed" in text
    assert "guaranteed" not in text and "will be admitted" not in text
    horizons = {m.horizon for m in plan.success_metrics}
    assert {"30 days", "3 months", "6 months"} <= horizons


# --- DQ5 strong-target policy in the action plan ------------------------------------

def _weak_current(p):
    """Low-confidence (weak) entry that still has a current verified deadline."""
    v = vopp([claim(ClaimCategory.DEADLINE, "15 March 2027")],
             name="Sparse Weak Opp", cid="c1")
    return v, SVC.match_one(p, v)


def _moderate_current(p):
    """A strong match downgraded into the moderate band (compat 45 >= 40)."""
    v = opp(cid="c2", deadline="15 March 2027")
    m = SVC.match_one(p, v).model_copy(update={"compatibility_score": 45})
    return v, m


def _plan_from(p, pairs):
    matches = [m for _, m in pairs]
    verified = [v for v, _ in pairs]
    report = ReportGenerator().generate(p, matches, verified)
    return report, GEN.generate(p, report)


def test_weak_current_deadline_has_no_application_actions():
    p = profile(**{"geography": "Kenya"})
    pair = _weak_current(p)
    report, plan = _plan_from(p, [pair])
    assert "weak match" in report.entries[0].priority_label.lower()
    assert plan.overview.n_priority_opportunities == 0
    assert not any(a.priority == ActionPriority.CRITICAL
                   for a in plan.immediate_priorities)
    text = str(plan.model_dump())
    assert "Begin application preparation" not in text
    assert "Draft tailored application materials" not in text
    assert plan.opportunity_next_steps == []


def test_moderate_current_deadline_has_no_application_actions():
    p = profile(**{"geography": "Kenya"})
    pair = _moderate_current(p)
    report, plan = _plan_from(p, [pair])
    assert "medium-priority" in report.entries[0].priority_label.lower()
    assert plan.overview.n_priority_opportunities == 0
    assert not any(a.priority == ActionPriority.CRITICAL
                   for a in plan.immediate_priorities)
    text = str(plan.model_dump())
    assert "Begin application preparation" not in text
    assert "Draft tailored application materials" not in text
    assert plan.opportunity_next_steps == []


def test_strong_current_deadline_keeps_application_steps():
    p = profile(**{"geography": "Kenya"})
    v = opp(cid="c3", deadline="15 March 2027")
    report, plan = _plan_from(p, [(v, SVC.match_one(p, v))])
    assert plan.overview.n_priority_opportunities == 1
    assert any(a.priority == ActionPriority.CRITICAL
               and "application preparation" in a.action.lower()
               for a in plan.immediate_priorities)
    steps = " ".join(plan.opportunity_next_steps[0].steps)
    assert "Draft tailored application materials" in steps


def test_strong_expired_deadline_gives_future_cycle_steps_only():
    p = profile(**{"geography": "Kenya"})
    v = opp(cid="c4", deadline="15 January 2026")
    report, plan = _plan_from(p, [(v, SVC.match_one(p, v))])
    assert plan.overview.n_priority_opportunities == 1
    ns = plan.opportunity_next_steps[0]
    assert "future-cycle preparation target" in ns.status_line
    assert "Draft tailored application materials" not in " ".join(ns.steps)
    assert "Monitor the official program page" in " ".join(ns.steps)
    assert not any(a.priority == ActionPriority.CRITICAL
                   for a in plan.immediate_priorities)


def test_wrong_type_not_reintroduced_in_report_plan_or_advisor():
    p = profile(**{"geography": "Kenya"})
    p.search_signals.objectives = [
        Objective(id="o1", type="internship", field="ML", horizon="now")
    ]
    v_wrong = vopp([claim(ClaimCategory.PROGRAM_TYPE, "scholarship"),
                    claim(ClaimCategory.DEADLINE, "15 March 2027")],
                   name="Wrong Type Scholarship", cid="c9")
    m_wrong = SVC.match_one(p, v_wrong)
    report = ReportGenerator().generate(p, [m_wrong], [v_wrong])
    plan = GEN.generate(p, report)
    assert report.entries == []
    assert plan.overview.n_priority_opportunities == 0
    assert plan.opportunity_next_steps == []
    ctx = build_advisor_context(p, [], [], report, plan)
    assert "Wrong Type Scholarship" not in ctx and "c9" not in ctx


def test_n_priority_opportunities_counts_strong_targets_only():
    p = profile(**{"geography": "Kenya"})
    strong_v = opp(cid="c5", deadline="15 March 2027")
    pairs = [_weak_current(p), _moderate_current(p),
             (strong_v, SVC.match_one(p, strong_v))]
    report, plan = _plan_from(p, pairs)
    assert len(report.entries) == 3          # weak/moderate stay visible
    assert plan.overview.n_priority_opportunities == 1


def test_weak_and_moderate_only_report_has_no_application_metrics():
    p = profile(**{"geography": "Kenya"})
    report, plan = _plan_from(p, [_weak_current(p), _moderate_current(p)])
    assert len(report.entries) == 2
    metrics = " ".join(m.metric for m in plan.success_metrics)
    assert "applications submitted" not in metrics
    assert not any(a.priority == ActionPriority.CRITICAL
                   for a in plan.immediate_priorities)
    assert plan.opportunity_next_steps == []


# --- API ---------------------------------------------------------------------------

def _seed_full(client, monkeypatch, opps):
    import backend.app.main as m
    from backend.app.matching.ranking import rank
    sid = client.post("/api/session").json()["session_id"]
    s = m.sessions.get(sid)
    p = profile(**{"geography": "Kenya"})
    p.profile_gaps = [ProfileGap(area="research/publications",
                                 why_it_matters="x", severity="high")]
    matches = rank([MatchingService().match_one(p, o) for o in opps], p)
    s.data["profile_analysis"] = p.model_dump(mode="json")
    s.data["verified"] = [o.model_dump(mode="json") for o in opps]
    s.data["matches"] = [x.model_dump(mode="json") for x in matches]
    s.data["report"] = ReportGenerator().generate(
        p, matches, opps).model_dump(mode="json")
    return sid


def test_api_action_plan_success(client, monkeypatch):
    sid = _seed_full(client, monkeypatch, [opp()])
    r = client.post("/api/action-plan", json={"session_id": sid})
    assert r.status_code == 200
    body = r.json()
    assert body["overview"]["n_priority_opportunities"] == 1
    assert body["opportunity_next_steps"][0]["steps"]
    import backend.app.main as m
    assert m.sessions.get(sid).data["action_plan"]


def test_api_action_plan_missing_session(client):
    assert client.post("/api/action-plan", json={"session_id": "x"}).status_code == 404


def test_api_action_plan_prerequisite_chain(client, monkeypatch):
    import backend.app.main as m
    sid = client.post("/api/session").json()["session_id"]
    r = client.post("/api/action-plan", json={"session_id": sid})
    assert r.status_code == 400 and "Phase 2A" in r.json()["error"]["message"]
    m.sessions.get(sid).data["profile_analysis"] = profile().model_dump(mode="json")
    r = client.post("/api/action-plan", json={"session_id": sid})
    assert r.status_code == 400 and "Phase 2C" in r.json()["error"]["message"]
    m.sessions.get(sid).data["verified"] = [opp().model_dump(mode="json")]
    r = client.post("/api/action-plan", json={"session_id": sid})
    assert r.status_code == 400 and "Phase 2D" in r.json()["error"]["message"]
    p = profile(**{"geography": "Kenya"})
    m.sessions.get(sid).data["matches"] = [MatchingService().match_one(
        p, opp()).model_dump(mode="json")]
    r = client.post("/api/action-plan", json={"session_id": sid})
    assert r.status_code == 400 and "Phase 2E report is required" in r.json()["error"]["message"]


def test_api_action_plan_selection_and_errors(client, monkeypatch):
    sid = _seed_full(client, monkeypatch, [opp(cid="c1"),
                                           opp(cid="c2", deadline="15 January 2026",
                                               name="Stale Opp")])
    r = client.post("/api/action-plan", json={"session_id": sid,
                                              "opportunity_ids": ["c2"]})
    assert r.status_code == 200
    body = r.json()
    assert len(body["opportunity_next_steps"]) == 1
    assert body["opportunity_next_steps"][0]["name"] == "Stale Opp"
    assert client.post("/api/action-plan", json={"session_id": sid,
                                                 "opportunity_ids": []}).status_code == 400
    r = client.post("/api/action-plan", json={"session_id": sid,
                                              "opportunity_ids": ["zz"]})
    assert r.status_code == 400 and "zz" in r.json()["error"]["message"]


def test_api_action_plan_default_uses_ranked_set(client, monkeypatch):
    sid = _seed_full(client, monkeypatch, [opp(cid="c1"), opp(cid="c2")])
    r = client.post("/api/action-plan", json={"session_id": sid})
    assert r.status_code == 200
    assert len(r.json()["opportunity_next_steps"]) == 2


def test_api_action_plan_session_isolation(client, monkeypatch):
    sid1 = _seed_full(client, monkeypatch, [opp(cid="c1")])
    sid2 = _seed_full(client, monkeypatch, [opp(cid="c9")])
    r1 = client.post("/api/action-plan", json={"session_id": sid1,
                                               "opportunity_ids": ["c9"]})
    assert r1.status_code == 400
    r2 = client.post("/api/action-plan", json={"session_id": sid2})
    assert r2.json()["opportunity_next_steps"][0]["candidate_id"] == "c9"


def test_legacy_endpoints_functional(client):
    assert client.get("/health").status_code == 200
    r = client.post("/api/match", json={
        "requirements": [{"kind": "degree_by_date",
                          "description": "Bachelor's degree by August 2027."}],
        "profile": {"summary": "", "evidence": [
            {"kind": "degree_by_date", "value": "graduation July 2027"}],
            "goals": [], "constraints": []}})
    assert r.status_code == 200


def test_unmapped_profile_gap_does_not_crash_plan():
    """Regression: live E2E (2026-10-08 audit) crashed with an unhandled 500
    when a 2A gap area matched no remediation keyword (action=None)."""
    from backend.app.schemas import ProfileGap
    p = profile(**{"geography": "Kenya"})
    p.profile_gaps = [ProfileGap(area="unusual gap with no remediation mapping",
                                 why_it_matters="matters somehow", severity="high"),
                      ProfileGap(area="research/publications",
                                 why_it_matters="funded programs favor research",
                                 severity="high")]
    opps = [opp()]
    matches = [MatchingService().match_one(p, o) for o in opps]
    rep = ReportGenerator().generate(p, matches, opps)
    plan = GEN.generate(p, rep)                     # must not raise
    kinds = [g.kind for g in plan.gap_actions]
    assert "known_gap" in kinds                     # mapped gap still present
    assert all(g.action for g in plan.gap_actions)  # no None actions
    assert "unusual gap" in plan.overview.preparation_priorities[0]
