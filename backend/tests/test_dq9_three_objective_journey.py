"""DQ9 simulated three-objective journey (docs/DISCOVERY_IMPROVEMENT_PLAN.md §4, §5).

One profile states three current objectives (a paid ML internship, a funded
master's scholarship, part-time work) and one long-term aspiration. The journey
runs through the real API with fakes only (no network, no Groq): profile →
discover → verify → match → report → action plan → advisor.

The fake search returns typed candidates per query; one candidate is a
self-funded degree programme, a type that matches none of the objectives
(COMPATIBLE_TYPES) and must be excluded everywhere the user can see it (Q4).
"""
import json

import pytest

from backend.app import limits
from backend.app.discovery.base import DiscoveryProvider, DiscoveryResult, DiscoveryService
from backend.app.llm.base import LLMChain
from backend.app.schemas import ClaimCategory, Objective, OpportunityCandidate
from backend.app.verification.extract import EvidenceDraft, StaticEvidenceExtractor
from backend.app.verification.fetcher import FetchResult
from backend.app.verification.pipeline import VerificationService
from backend.tests.fakes import FakeLLM
from backend.tests.test_advisor_2g import GOOD_REPLY
from backend.tests.test_discovery_2b import FULL_SIG, make_analysis

INTERN, SCHOLAR, JOB, MSC = ("https://intern.example.org/ml", "https://scholar.example.org/ai",
                             "https://jobs.example.org/student", "https://uni.example.org/msc")
PAGES = {
    INTERN: "Paid summer internship in machine learning for students. Applications close 15 March 2027.",
    SCHOLAR: "Fully funded master's scholarship in AI covering tuition and living costs. "
             "Applications close 6 March 2027.",
    JOB: "Part-time student job in machine learning, 15 hours per week, paid hourly. "
         "Applications close 30 April 2027.",
    MSC: "Self-funded MSc Data Science programme, tuition 30,000 EUR. Applications close 1 May 2027.",
}


def _draft(cat, value, snippet, url):
    return EvidenceDraft(category=cat, value=value, snippet=snippet, source_url=url)


DRAFTS = [
    _draft(ClaimCategory.PROGRAM_TYPE, "internship", "Paid summer internship in machine learning", INTERN),
    _draft(ClaimCategory.FUNDING, "paid", "Paid summer internship", INTERN),
    _draft(ClaimCategory.DEADLINE, "15 March 2027", "Applications close 15 March 2027", INTERN),
    _draft(ClaimCategory.PROGRAM_TYPE, "scholarship", "Fully funded master's scholarship in AI", SCHOLAR),
    _draft(ClaimCategory.FUNDING, "fully funded",
           "Fully funded master's scholarship in AI covering tuition and living costs", SCHOLAR),
    _draft(ClaimCategory.DEADLINE, "6 March 2027", "Applications close 6 March 2027", SCHOLAR),
    _draft(ClaimCategory.PROGRAM_TYPE, "part-time job", "Part-time student job in machine learning", JOB),
    _draft(ClaimCategory.DEADLINE, "30 April 2027", "Applications close 30 April 2027", JOB),
    _draft(ClaimCategory.PROGRAM_TYPE, "degree programme", "Self-funded MSc Data Science programme", MSC),
]

OBJECTIVES = [
    Objective(id="o1", type="internship", field="Machine Learning", compensation="paid", horizon="now",
              quote="paid summer internship in machine learning", source_fields=["immediate_priority"]),
    Objective(id="o2", type="scholarship", field="AI", level="master's", horizon="now",
              quote="fully funded master's scholarship in AI", source_fields=["immediate_priority"]),
    Objective(id="o3", type="part_time_job", schedule="part_time", horizon="now",
              quote="part-time work while studying", source_fields=["personal_story"]),
    Objective(id="o4", type="research_position", horizon="later",
              quote="Applied ML research for public-interest work in ten years", source_fields=["career_goals"]),
]

PROFILE = {
    "immediate_priority": "A paid summer internship in machine learning and a fully funded master's scholarship in AI",
    "personal_story_background": "Final-year Computer Science student. I also need part-time work while "
                                 "studying to cover rent.",
    "target_fields_specializations": ["Machine Learning"],
    "career_goals": ["Applied ML research for public-interest work in ten years."],
}


class _Pages:
    def fetch(self, url):
        return FetchResult(requested_url=url, final_url=url, status=200, content_type="text/html", text=PAGES[url])


def _cand(name, url, opportunity_type):
    return OpportunityCandidate(name=name, url=url, source="live_search", discovered_via="fake_typed_search",
                                opportunity_type=opportunity_type)


class TypedSearch(DiscoveryProvider):
    """Returns candidates whose stated type follows the query's subject."""
    def __init__(self):
        self.queries: list[str] = []

    @property
    def name(self):  # type: ignore[override]
        return "fake_typed_search"

    def available(self) -> bool:
        return True

    def discover(self, query, *, max_results=8):
        self.queries.append(query)
        q = query.lower()
        found = []
        if "intern" in q:
            found += [_cand("ML Summer Internship", INTERN, "internship"),
                      _cand("MSc Data Science Programme", MSC, "degree_program")]
        if "scholarship" in q:
            found.append(_cand("AI Master's Scholarship", SCHOLAR, "scholarship"))
        if "part-time" in q:
            found.append(_cand("Part-time ML Student Job", JOB, "part_time_job"))
        return DiscoveryResult(candidates=found[:max_results], live_search_used=True,
                               provider=self.name, tokens_spent=500)


class RecordingLLM(FakeLLM):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.messages: list = []

    def complete(self, messages, **kw):
        self.messages.append(messages)
        return super().complete(messages, **kw)


@pytest.fixture()
def journey(client, monkeypatch):
    import backend.app.main as m
    analysis = make_analysis(**dict(FULL_SIG, objectives=[o.model_dump() for o in OBJECTIVES]))
    search = TypedSearch()
    advisor_llm = RecordingLLM("f", content=GOOD_REPLY)
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([FakeLLM("fake", content=json.dumps(analysis.model_dump(mode="json")))]))
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=search))
    monkeypatch.setattr(m, "verification_service",
                        VerificationService(fetcher=_Pages(), extractor=StaticEvidenceExtractor(DRAFTS)))
    monkeypatch.setattr(m.advisor_service, "chain", LLMChain([advisor_llm]))

    out: dict = {"search": search, "advisor_llm": advisor_llm}
    profile = client.post("/api/profile", json={"session_id": None, "profile": PROFILE})
    assert profile.status_code == 200, profile.text
    out["profile"] = profile.json()
    sid, gen = out["profile"]["session_id"], out["profile"]["generation"]
    out["discover"] = client.post("/api/discover", json={"session_id": sid, "generation": gen}).json()
    gen = out["discover"]["generation"]
    for cid in out["discover"]["selected_ids"]:
        r = client.post("/api/verify", json={"session_id": sid, "generation": gen, "candidate_ids": [cid]})
        assert r.status_code == 200, r.text
    assert client.post("/api/match", json={"session_id": sid, "generation": gen}).status_code == 200
    out["report"] = client.post("/api/report", json={"session_id": sid, "generation": gen}).json()
    out["plan"] = client.post("/api/action-plan", json={"session_id": sid, "generation": gen}).json()
    chat = client.post("/api/advisor/chat", json={"session_id": sid, "generation": gen,
                                                  "message": "Which opportunity should I start with?"})
    assert chat.status_code == 200, chat.text
    out["summary"] = client.get(f"/api/session/{sid}").json()
    return out


def _by_name(candidates):
    return {c["name"]: c for c in candidates}


def test_three_current_objectives_and_one_later_aspiration_are_extracted(journey):
    objs = {o["id"]: (o["type"], o["horizon"]) for o in journey["profile"]["analysis"]["search_signals"]["objectives"]}
    assert objs == {"o1": ("internship", "now"), "o2": ("scholarship", "now"),
                    "o3": ("part_time_job", "now"), "o4": ("research_position", "later")}


def test_every_current_objective_is_searched_within_the_four_query_cap(journey):
    queries = journey["discover"]["queries"]
    assert len(queries) <= 4 and len(journey["search"].queries) == len(queries)
    per_objective = {o["id"]: o for o in journey["summary"]["discovery"]["objectives"]}
    for oid in ("o1", "o2", "o3"):
        assert per_objective[oid]["attempted_query_indices"], oid
    assert not per_objective["o4"].get("attempted_query_indices")   # horizon "later" is not searched
    for q in journey["search"].queries:
        assert "none" not in q.lower().split() and "null" not in q.lower()


def test_wrong_type_candidate_is_excluded_at_selection_and_counted(journey):
    d = journey["discover"]
    cands = _by_name(d["candidates"])
    msc = cands["MSc Data Science Programme"]
    assert msc["excluded_reason"] == "wrong_type"
    assert msc["candidate_id"] not in d["selected_ids"]
    stats = journey["summary"]["discovery"]["selection_statistics"]
    assert stats["excluded_wrong_type"] == 1
    assert stats["excluded_wrong_type_ids"] == [msc["candidate_id"]]


def test_each_current_objective_keeps_its_own_selected_opportunity(journey):
    objectives = {o["id"]: o for o in journey["summary"]["discovery"]["objectives"]}
    names = {c["candidate_id"]: c["name"] for c in journey["discover"]["candidates"]}
    assert [names[i] for i in objectives["o1"]["selected_candidate_ids"]] == ["ML Summer Internship"]
    assert [names[i] for i in objectives["o2"]["selected_candidate_ids"]] == ["AI Master's Scholarship"]
    assert [names[i] for i in objectives["o3"]["selected_candidate_ids"]] == ["Part-time ML Student Job"]
    assert not objectives["o4"].get("attempted_query_indices")


def test_report_has_one_entry_per_objective_and_no_wrong_type(journey):
    entries = {e["name"]: e for e in journey["report"]["entries"]}
    assert set(entries) == {"ML Summer Internship", "AI Master's Scholarship", "Part-time ML Student Job"}
    assert entries["ML Summer Internship"]["objective_ids"] == ["o1"]
    assert entries["AI Master's Scholarship"]["objective_ids"] == ["o2"]
    assert entries["Part-time ML Student Job"]["objective_ids"] == ["o3"]


def test_w1_w2_card_wording_has_no_unearned_strong_claim_and_no_internal_ids(journey):
    """DQ5/DQ7 wording fixes approved 2026-11-29: the rationale never claims a
    "strong fit" on its own (the label carries the verdict) and user-facing text
    never shows objective ids such as "o2"."""
    import re
    internal_fields = {"objective_ids", "candidate_id", "evidence_ids", "query_indices", "query_themes"}
    for e in journey["report"]["entries"]:
        shown = json.dumps({k: v for k, v in e.items() if k not in internal_fields})
        assert "Strong fit because" not in shown
        assert not re.search(r"\bo\d\b", shown), shown
        assert "objective_alignment aligns" not in e["rationale"]
    internship = next(e for e in journey["report"]["entries"] if e["name"] == "ML Summer Internship")
    assert "this is a internship" not in internship["rationale"]
    assert "matches your internship goal" in internship["rationale"]
    job = next(e for e in journey["report"]["entries"] if e["name"] == "Part-time ML Student Job")
    assert "part time job" in job["rationale"] and "part_time_job" not in job["rationale"]


def test_wrong_type_never_reaches_report_plan_or_advisor(journey):
    assert "MSc Data Science" not in json.dumps(journey["report"])
    assert "MSc Data Science" not in json.dumps(journey["plan"])
    sent_to_advisor = json.dumps(journey["advisor_llm"].messages)
    assert "MSc Data Science" not in sent_to_advisor
    for name in ("ML Summer Internship", "AI Master's Scholarship", "Part-time ML Student Job"):
        assert name in sent_to_advisor


def test_dq9_report_tool_passes_every_check_on_the_simulated_run(journey, client):
    """backend/tools/dq9_report.py, fed the same GET responses it reads from a live backend."""
    from backend.tools import dq9_report
    sid = journey["profile"]["session_id"]
    base = f"/api/session/{sid}"
    data = {"summary": client.get(base).json(), "analysis": client.get(base + "/analysis").json(),
            "report": client.get(base + "/report").json(), "plan": client.get(base + "/action-plan").json(),
            "history": client.get(base + "/advisor/history").json()}
    results = dq9_report.checks(data)
    assert results and all(ok is not False for _, ok, _ in results), results
    text = dq9_report.render(data)
    assert sid not in text                                         # never prints the session ID
    assert "MSc Data Science" not in text.split("## Report entries")[1]
    assert "Which opportunity should I start with?" in text          # advisor turn kept for the wording review


def test_dq9_report_tool_refuses_a_non_loopback_backend():
    from backend.tools import dq9_report
    with pytest.raises(SystemExit):
        dq9_report.fetch("https://beyond.example.com", "s")


def test_plan_gives_application_steps_only_to_strong_targets(journey):
    from backend.tools import dq9_report

    strong = [e for e in journey["report"]["entries"]
              if dq9_report.is_strong_priority_label(e["priority_label"])]
    if not strong:
        assert journey["plan"]["opportunity_next_steps"] == []
    named = {s.get("name") for s in journey["plan"]["opportunity_next_steps"]}
    assert named <= {e["name"] for e in strong}


def _dq5_result(data: dict):
    from backend.tools import dq9_report

    return next(row for row in dq9_report.checks(data)
                if row[0] == "DQ5: application steps only for strong targets")


def _report_data(entries: list[dict], plan: dict | None) -> dict:
    return {
        "summary": {"discovery": {"query_runs": [], "objectives": [], "selection_statistics": {}}},
        "analysis": {},
        "report": {"entries": entries},
        "plan": plan,
        "history": {},
    }


@pytest.mark.parametrize("label,expected", [
    ("high-priority (apply-ready)", True),
    ("high-priority (verify eligibility before applying)", True),
    ("High-Priority (apply-ready)", True),
    ("high priority", True),
    ("strong fit — unknown_timing", True),
    ("strong fit — conflicting_dates", True),
    ("future-cycle preparation target", True),
    ("future-cycle preparation target (verify eligibility)", True),
    ("Future-Cycle Preparation Target (Verify Eligibility)", True),
    ("future-cycle preparation target (moderate fit)", False),
    ("medium-priority (moderate fit)", False),
    ("moderate fit — unknown_timing", False),
    ("weak match — not a recommended target", False),
    ("evidence suggests ineligibility — confirm before investing time", False),
    ("excluded (wrong opportunity type)", False),
    ("", False),
    ("   ", False),
    (None, False),
])
def test_is_strong_priority_label_classification(label, expected):
    from backend.tools import dq9_report

    assert dq9_report.is_strong_priority_label(label) is expected


def test_dq5_passes_with_non_empty_steps_for_all_strong_label_types():
    from backend.tools import dq9_report

    entries = [
        {"candidate_id": "s1", "name": "Apply Ready", "priority_label": "high-priority (apply-ready)"},
        {"candidate_id": "s2", "name": "Verify Elig", "priority_label": "high-priority (verify eligibility before applying)"},
        {"candidate_id": "s3", "name": "Unknown Timing", "priority_label": "strong fit — unknown_timing"},
        {"candidate_id": "s4", "name": "Conflicting Dates", "priority_label": "strong fit — conflicting_dates"},
        {"candidate_id": "s5", "name": "Future Cycle", "priority_label": "future-cycle preparation target"},
        {"candidate_id": "s6", "name": "Future Verify", "priority_label": "future-cycle preparation target (verify eligibility)"},
        {"candidate_id": "n1", "name": "Weak Target", "priority_label": "weak match — not a recommended target"},
        {"candidate_id": "n2", "name": "Medium Target", "priority_label": "medium-priority (moderate fit)"},
        {"candidate_id": "n3", "name": "Future Moderate", "priority_label": "future-cycle preparation target (moderate fit)"},
    ]
    steps = [
        {"candidate_id": e["candidate_id"], "name": e["name"], "steps": ["Prepare application"]}
        for e in entries[:6]
    ]
    data = _report_data(entries, {"opportunity_next_steps": steps})
    title, ok, ev = _dq5_result(data)
    assert title == "DQ5: application steps only for strong targets"
    assert ok is True
    for strong_entry in entries[:6]:
        assert strong_entry["name"] in ev
    assert "Weak Target" not in ev
    assert "| DQ5: application steps only for strong targets | PASS |" in dq9_report.render(data)


def test_dq5_end_to_end_real_generators_non_empty_steps():
    from backend.app.matching.scoring import MatchingService
    from backend.app.planning.generator import ActionPlanGenerator
    from backend.app.reporting.generator import ReportGenerator
    from backend.tests.test_matching_2d import claim, profile, vopp
    from backend.tools import dq9_report

    svc = MatchingService()
    p = profile(geography="Kenya")
    opps = [
        vopp([
            claim(ClaimCategory.DEGREE_LEVEL, "Master's programme"),
            claim(ClaimCategory.FIELD, "Machine Learning"),
            claim(ClaimCategory.FUNDING, "fully funded covering tuition and living"),
            claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "students from across Africa"),
            claim(ClaimCategory.DEADLINE, "15 January 2027"),
        ], name="AIMS ML Master's", cid="c_strong"),
        vopp([
            claim(ClaimCategory.DEGREE_LEVEL, "Master's programme"),
            claim(ClaimCategory.FIELD, "Machine Learning"),
            claim(ClaimCategory.FUNDING, "fully funded covering tuition and living"),
            claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "students from across Africa"),
            claim(ClaimCategory.DEADLINE, "15 January 2026"),
        ], name="AIMS Next Cycle", cid="c_prep"),
        vopp([
            claim(ClaimCategory.DEGREE_LEVEL, "Master's programme"),
        ], name="Low Confidence Opp", cid="c_weak"),
    ]
    matches = [svc.match_one(p, o) for o in opps]
    assert any(m.confidence_score >= 40 for m in matches)
    report = ReportGenerator().generate(p, matches, opps)
    plan = ActionPlanGenerator().generate(p, report)

    plan_dict = plan.model_dump(mode="json")
    report_dict = report.model_dump(mode="json")
    assert plan_dict["opportunity_next_steps"], "expected non-empty opportunity_next_steps"
    stepped_names = {s["name"] for s in plan_dict["opportunity_next_steps"]}
    assert stepped_names == {"AIMS ML Master's", "AIMS Next Cycle"}

    data = _report_data(report_dict["entries"], plan_dict)
    _, ok, ev = _dq5_result(data)
    assert ok is True, ev
    assert "| DQ5: application steps only for strong targets | PASS |" in dq9_report.render(data)


@pytest.mark.parametrize("bad_label", [
    "weak match — not a recommended target",
    "medium-priority (moderate fit)",
    "future-cycle preparation target (moderate fit)",
])
def test_dq5_fails_when_non_strong_entry_has_steps(bad_label):
    from backend.tools import dq9_report

    entries = [
        {"candidate_id": "c_strong", "name": "Strong Opp", "priority_label": "high-priority (apply-ready)"},
        {"candidate_id": "c_bad", "name": "Non-Strong Opp", "priority_label": bad_label},
    ]
    steps = [
        {"candidate_id": "c_strong", "name": "Strong Opp"},
        {"candidate_id": "c_bad", "name": "Non-Strong Opp"},
    ]
    data = _report_data(entries, {"opportunity_next_steps": steps})
    _, ok, _ = _dq5_result(data)
    assert ok is False
    assert "| DQ5: application steps only for strong targets | FAIL |" in dq9_report.render(data)


@pytest.mark.parametrize("bad_step", [
    {"opportunity_name": "Strong Opp"},
    {"candidate_id": "c_strong"},
    {"candidate_id": "c_strong", "name": None},
    {"candidate_id": "c_strong", "name": ""},
    "not-a-dict",
])
def test_dq5_fails_on_missing_or_wrong_name_key_with_visible_evidence(bad_step):
    entries = [
        {"candidate_id": "c_strong", "name": "Strong Opp", "priority_label": "high-priority (apply-ready)"},
        {"name": None, "priority_label": "high-priority (apply-ready)"},
    ]
    data = _report_data(entries, {"opportunity_next_steps": [bad_step]})
    _, ok, ev = _dq5_result(data)
    assert ok is False
    assert "<missing>" in ev


def test_dq5_fails_on_unknown_or_excluded_name():
    entries = [
        {"candidate_id": "c_strong", "name": "Strong Opp", "priority_label": "high-priority (apply-ready)"},
    ]
    data = _report_data(entries, {"opportunity_next_steps": [{"candidate_id": "c_other", "name": "Unknown Opp"}]})
    _, ok, ev = _dq5_result(data)
    assert ok is False
    assert "Unknown Opp" in ev


def test_dq5_prevents_duplicate_name_masking_and_allows_minimal_dicts():
    entries = [
        {"candidate_id": "c_strong", "name": "Shared Name", "priority_label": "high-priority (apply-ready)"},
        {"candidate_id": "c_weak", "name": "Shared Name", "priority_label": "weak match — not a recommended target"},
    ]
    _, ok_weak, _ = _dq5_result(_report_data(
        entries, {"opportunity_next_steps": [{"candidate_id": "c_weak", "name": "Shared Name"}]}))
    assert ok_weak is False

    _, ok_strong, _ = _dq5_result(_report_data(
        entries, {"opportunity_next_steps": [{"candidate_id": "c_strong", "name": "Shared Name"}]}))
    assert ok_strong is True

    minimal_entries = [{"name": "Minimal Strong", "priority_label": "high-priority (apply-ready)"}]
    _, ok_min_no_id, _ = _dq5_result(_report_data(
        minimal_entries, {"opportunity_next_steps": [{"name": "Minimal Strong"}]}))
    assert ok_min_no_id is True

    _, ok_min_with_step_id, _ = _dq5_result(_report_data(
        minimal_entries, {"opportunity_next_steps": [{"candidate_id": "c1", "name": "Minimal Strong"}]}))
    assert ok_min_with_step_id is True


def test_dq5_edge_cases_empty_steps_and_none_plan_and_q4_missing_name():
    from backend.tools import dq9_report

    entries = [{"candidate_id": "c1", "name": "Strong Opp", "priority_label": "high-priority (apply-ready)"}]
    _, ok_empty, _ = _dq5_result(_report_data(entries, {"opportunity_next_steps": []}))
    assert ok_empty is True

    none_plan_data = _report_data(entries, None)
    _, ok_none, _ = _dq5_result(none_plan_data)
    assert ok_none is None
    assert "| DQ5: application steps only for strong targets | n/a |" in dq9_report.render(none_plan_data)

    leaked_no_name = {
        "summary": {"discovery": {"query_runs": [], "objectives": [],
                                  "selection_statistics": {"excluded_wrong_type_ids": ["bad_id"]}}},
        "analysis": {},
        "report": {"entries": [{"candidate_id": "bad_id"}]},
        "plan": None,
        "history": {},
    }
    q4 = next(r for r in dq9_report.checks(leaked_no_name) if r[0].startswith("Q4:"))
    assert q4[1] is False
    assert "<missing>" in q4[2]
