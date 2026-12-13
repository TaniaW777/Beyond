"""Phase 2E tests: report contract, preservation of 2D outputs, epistemic
boundaries, determinism, API behavior."""
import pytest

from backend.app.matching.scoring import MatchingService
from backend.app.reporting.generator import ReportGenerator
from backend.app.schemas import (Claim, ClaimCategory, ClaimStatus, EvidenceItem,
                                 FundingFit, OpportunityCandidate,
                                 OpportunityMatch, ProfileAnalysis,
                                 SourceClassification, VerifiedOpportunity)
from backend.tests.test_matching_2d import claim, profile, vopp

SVC = MatchingService()
GEN = ReportGenerator()


def full_opp(cid="c1", name="AIMS AI for Science Master's", deadline="15 January 2027"):
    return vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "Master's programme"),
        claim(ClaimCategory.FIELD, "Machine Learning"),
        claim(ClaimCategory.FUNDING, "fully funded covering tuition and living"),
        claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "students from across Africa"),
        claim(ClaimCategory.DEADLINE, deadline),
        claim(ClaimCategory.ACADEMIC_REQUIREMENTS, "BSc in a STEM field"),
    ], name=name, cid=cid)


def report_for(p=None, opps=None, matches=None):
    p = p or profile(**{"geography": "Kenya"})
    opps = opps or [full_opp()]
    matches = matches or [SVC.match_one(p, o) for o in opps]
    return GEN.generate(p, matches, opps)


# --- contract + preservation --------------------------------------------------

def test_report_contract_and_overview():
    r = report_for()
    assert r.overview.n_opportunities == 1
    assert "Phase 2D" in r.overview.ordering_basis
    assert "estimates" in r.overview.scores_disclaimer
    assert r.overview.limitations
    assert r.entries[0].rank == 1


def test_ranking_order_preserved_exactly():
    p = profile(**{"geography": "Kenya"})
    opps = [full_opp(cid="c1"), vopp([claim(ClaimCategory.FIELD, "Classical Literature")],
                                     name="Weak", cid="c2")]
    matches = [SVC.match_one(p, o) for o in opps]
    r = GEN.generate(p, matches, opps)
    assert [e.rank for e in r.entries] == [1, 2]
    assert [e.candidate_id for e in r.entries] == [m.candidate_id for m in matches]


def test_scores_and_statuses_preserved_exactly():
    p = profile(**{"geography": "Kenya"})
    opp = full_opp()
    m = SVC.match_one(p, opp)
    r = GEN.generate(p, [m], [opp])
    e = r.entries[0]
    assert e.compatibility_score == m.compatibility_score
    assert e.confidence_score == m.confidence_score
    assert e.eligibility_status == m.eligibility_status.value
    assert e.actionability_status == m.actionability_status.value
    assert e.funding.fit == m.funding_fit.value


def test_funding_wording_evidence_based():
    r = report_for()
    f = r.entries[0].funding
    assert f.fit == FundingFit.FULLY_FUNDED_INDICATED.value
    assert "full funding" in f.statement
    assert f.status == "verified"
    assert f.verified_quote                    # quote preserved for audit


def test_unknown_funding_remains_unknown():
    p = profile()
    opp = vopp([claim(ClaimCategory.FIELD, "Machine Learning")], cid="c1")
    r = GEN.generate(p, [SVC.match_one(p, opp)], [opp])
    f = r.entries[0].funding
    assert f.fit == FundingFit.NO_FUNDING_EVIDENCE.value
    assert "could not be verified" in f.statement or "No funding evidence" in f.statement
    assert f.verified_quote is None


def test_conflicting_funding_stated_not_resolved():
    p = profile()
    opp = vopp([Claim(field="funding", value=None, status=ClaimStatus.CONFLICTING,
                      quote="a | b", category=ClaimCategory.FUNDING,
                      evidence_ids=["ev0"], source_url="https://o.org/x")], cid="c1")
    r = GEN.generate(p, [SVC.match_one(p, opp)], [opp])
    f = r.entries[0].funding
    assert f.status == "conflicting" and "conflicting" in f.statement.lower()


def test_stale_deadline_not_converted_to_future():
    p = profile(**{"geography": "Kenya"})
    opp = full_opp(deadline="Deadline 15 January 2026")   # past
    m = SVC.match_one(p, opp)
    r = GEN.generate(p, [m], [opp])
    d = r.entries[0].deadline
    assert d.status == "stale"
    assert "No future deadline was inferred" in d.note
    assert "2027" not in d.note               # no invented next cycle
    assert r.entries[0].priority_label.startswith("future-cycle")


def test_unknown_deadline_stays_unknown():
    p = profile()
    opp = vopp([claim(ClaimCategory.FIELD, "Machine Learning")], cid="c1")
    r = GEN.generate(p, [SVC.match_one(p, opp)], [opp])
    assert r.entries[0].deadline.status == "unknown"
    assert r.entries[0].deadline.value is None


def test_unknown_eligibility_not_converted_to_ineligible():
    p = profile()     # no country -> citizenship unknown
    opp = vopp([claim(ClaimCategory.FIELD, "Machine Learning")], cid="c1")
    m = SVC.match_one(p, opp)
    r = GEN.generate(p, [m], [opp])
    assert r.entries[0].eligibility_status in ("potentially_eligible", "unknown")
    assert "ineligible" not in r.entries[0].eligibility_status


def test_evidence_ids_and_urls_preserved():
    r = report_for()
    e = r.entries[0]
    assert e.evidence_ids                      # audit trail intact
    assert e.source_url and e.source_url.startswith("https://")


def test_epistemic_notes_preserved():
    p = profile()
    opp = vopp([claim(ClaimCategory.DEADLINE, "6 March 2026",
                      status=ClaimStatus.STALE)], name="Stale Opp", cid="c1")
    r = GEN.generate(p, [SVC.match_one(p, opp)], [opp])
    assert any("stale" in n for n in r.entries[0].epistemic_notes)


def test_gaps_distinguish_unknown_from_contradicted():
    p = profile(**{"geography": "Germany"})
    opp = vopp([claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "only citizens of Kenya"),
                claim(ClaimCategory.FIELD, "Machine Learning")], cid="c1")
    m = SVC.match_one(p, opp)
    r = GEN.generate(p, [m], [opp])
    e = r.entries[0]
    assert any("citizenship" in x.lower() for x in e.risks)      # contradicted
    assert e.unknowns                                            # unknowns listed separately
    assert not any("probably not eligible" in x.lower() for x in e.unknowns + e.gaps)


def test_rationale_traceable_no_generic_filler():
    r = report_for()
    rationale = r.entries[0].rationale.lower()
    assert any(w in rationale for w in ("field", "degree", "career", "funding"))
    assert "passionate" not in rationale and "hardworking" not in rationale


def test_strategy_is_advice_not_requirements():
    r = report_for()
    s = r.entries[0].strategy
    assert s.emphasize and s.verify
    assert any("not verified" in p or "exact document list is not verified" in p
               for p in s.prepare)


def test_match_without_verified_data_is_skipped_never_guessed():
    p = profile(**{"geography": "Kenya"})
    m = SVC.match_one(p, full_opp())           # but no VerifiedOpportunity supplied
    r = GEN.generate(p, [m], [])
    assert r.entries == []
    assert r.overview.n_opportunities == 0


def test_deterministic_for_identical_input():
    p = profile(**{"geography": "Kenya"})
    opps = [full_opp(), vopp([claim(ClaimCategory.FIELD, "Classical Literature")],
                             name="Weak", cid="c2")]
    matches = [SVC.match_one(p, o) for o in opps]
    r1 = GEN.generate(p, matches, opps)
    r2 = GEN.generate(p, matches, opps)
    e1 = [e.model_dump(exclude={"generated_at": True}) for e in r1.entries]
    e2 = [e.model_dump(exclude={"generated_at": True}) for e in r2.entries]
    assert e1 == e2
    assert r1.overview.model_dump() == r2.overview.model_dump()


# --- API ------------------------------------------------------------------------

def _seed_full(client, monkeypatch, opps, analysis=None):
    import backend.app.main as m
    sid = client.post("/api/session").json()["session_id"]
    s = m.sessions.get(sid)
    p = analysis or profile(**{"geography": "Kenya"})
    s.data["profile_analysis"] = p.model_dump(mode="json")
    s.data["verified"] = [o.model_dump(mode="json") for o in opps]
    s.data["matches"] = [SVC.match_one(p, o).model_dump(mode="json") for o in opps]
    return sid


def test_api_report_success(client, monkeypatch):
    sid = _seed_full(client, monkeypatch, [full_opp()])
    r = client.post("/api/report", json={"session_id": sid})
    assert r.status_code == 200
    body = r.json()
    assert body["overview"]["n_opportunities"] == 1
    assert body["entries"][0]["rank"] == 1
    import backend.app.main as m
    assert m.sessions.get(sid).data["report"]


def test_api_report_missing_session(client):
    assert client.post("/api/report", json={"session_id": "nope"}).status_code == 404


def test_api_report_missing_prerequisites(client, monkeypatch):
    import backend.app.main as m
    sid = client.post("/api/session").json()["session_id"]
    r = client.post("/api/report", json={"session_id": sid})
    assert r.status_code == 400 and "profile" in r.json()["error"]["message"]
    m.sessions.get(sid).data["profile_analysis"] = profile().model_dump(mode="json")
    r = client.post("/api/report", json={"session_id": sid})
    assert r.status_code == 400 and "verify" in r.json()["error"]["message"]
    m.sessions.get(sid).data["verified"] = [full_opp().model_dump(mode="json")]
    r = client.post("/api/report", json={"session_id": sid})
    assert r.status_code == 400 and "match" in r.json()["error"]["message"]


def test_api_report_selected_ids(client, monkeypatch):
    sid = _seed_full(client, monkeypatch, [full_opp(cid="c1"),
                                           full_opp(cid="c2", name="Second Opp")])
    r = client.post("/api/report", json={"session_id": sid, "opportunity_ids": ["c2"]})
    assert r.status_code == 200
    body = r.json()
    assert len(body["entries"]) == 1
    assert body["entries"][0]["candidate_id"] == "c2"
    assert body["overview"]["n_opportunities"] == 1


def test_api_report_empty_selection_rejected(client, monkeypatch):
    sid = _seed_full(client, monkeypatch, [full_opp()])
    r = client.post("/api/report", json={"session_id": sid, "opportunity_ids": []})
    assert r.status_code == 400


def test_api_report_unknown_ids_rejected(client, monkeypatch):
    sid = _seed_full(client, monkeypatch, [full_opp()])
    r = client.post("/api/report", json={"session_id": sid, "opportunity_ids": ["zz"]})
    assert r.status_code == 400 and "zz" in r.json()["error"]["message"]


def test_api_report_session_isolation(client, monkeypatch):
    sid1 = _seed_full(client, monkeypatch, [full_opp(cid="c1")])
    sid2 = _seed_full(client, monkeypatch, [full_opp(cid="c9", name="Other")])
    r1 = client.post("/api/report", json={"session_id": sid1,
                                          "opportunity_ids": ["c9"]})
    assert r1.status_code == 400                     # c9 not in session 1
    r2 = client.post("/api/report", json={"session_id": sid2})
    assert r2.json()["entries"][0]["candidate_id"] == "c9"


def test_legacy_endpoints_still_functional(client, monkeypatch):
    # 2A-era matcher demo + session endpoints untouched by 2E
    assert client.get("/health").status_code == 200
    r = client.post("/api/match", json={
        "requirements": [{"kind": "degree_by_date",
                          "description": "Bachelor's degree by August 2027."}],
        "profile": {"summary": "", "evidence": [
            {"kind": "degree_by_date", "value": "graduation July 2027"}],
            "goals": [], "constraints": []}})
    assert r.status_code == 200
