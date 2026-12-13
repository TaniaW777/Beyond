"""Phase 2D tests I–J: ranking behavior, API, session isolation, determinism."""
import pytest

from backend.app.matching.ranking import rank
from backend.app.matching.scoring import MatchingService
from backend.app.schemas import (ClaimCategory, ClaimStatus, EligibilityStatus,
                                 ProfileAnalysis)
from backend.tests.test_matching_2d import claim, profile, vopp

SVC = MatchingService()


def opp_full_funded(cid="c1", name="Obscure Fully Funded ML Program"):
    return vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "Master's programme"),
        claim(ClaimCategory.FIELD, "Machine Learning"),
        claim(ClaimCategory.FUNDING, "fully funded covering tuition and living"),
        claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "open to students from across Africa"),
        claim(ClaimCategory.DEADLINE, "Applications close 15 January 2027"),
    ], name=name, cid=cid)


def opp_weak(cid="c2", name="Famous Elite University Low-Fit Program"):
    return vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "PhD programme"),
        claim(ClaimCategory.FIELD, "Classical Literature"),
    ], name=name, cid=cid)


# --- I. ranking ---------------------------------------------------------------

def test_strong_fit_ranks_above_weak_fit():
    p = profile(**{"geography": "Kenya"})
    ranked = rank([SVC.match_one(p, opp_weak()), SVC.match_one(p, opp_full_funded())], p)
    assert ranked[0].opportunity_name.startswith("Obscure")
    assert ranked[0].compatibility_score > ranked[1].compatibility_score


def test_obscure_beats_famous_never_prestige():
    # the "famous" name must not influence ranking: identical claims -> same rank inputs
    p = profile(**{"geography": "Kenya"})
    a = opp_full_funded(cid="c1", name="Unknown Tiny Program")
    b = opp_full_funded(cid="c2", name="World-Famous Elite Brand Program")
    ranked = rank([SVC.match_one(p, b), SVC.match_one(p, a)], p)
    # tie -> stable candidate_id tie-break (c2 > c1 lexicographically)
    assert ranked[0].candidate_id == "c2" and ranked[1].candidate_id == "c1"
    assert ranked[0].compatibility_score == ranked[1].compatibility_score


def test_funding_affects_ranking_when_required():
    p = profile()  # funding_requirement explicitly stated
    unfunded = vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
        claim(ClaimCategory.FIELD, "Machine Learning"),
    ], name="No funding evidence", cid="c9")
    funded = vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
        claim(ClaimCategory.FIELD, "Machine Learning"),
        claim(ClaimCategory.FUNDING, "fully funded"),
    ], name="Funded", cid="c8")
    ranked = rank([SVC.match_one(p, unfunded), SVC.match_one(p, funded)], p)
    assert ranked[0].opportunity_name == "Funded"


def test_expired_not_ranked_as_actionable():
    p = profile(**{"geography": "Kenya"})
    expired = vopp([
        claim(ClaimCategory.DEGREE_LEVEL, "Master's"),
        claim(ClaimCategory.FIELD, "Machine Learning"),
        claim(ClaimCategory.FUNDING, "fully funded"),
        claim(ClaimCategory.DEADLINE, "Deadline 15 January 2026"),   # past
    ], name="Expired great fit", cid="c1")
    active = opp_full_funded(cid="c2", name="Active good fit")
    ranked = rank([SVC.match_one(p, expired), SVC.match_one(p, active)], p)
    assert ranked[0].actionability_status.value == "actionable"
    assert ranked[1].actionability_status.value == "expired_prep_target"
    assert "preparation" in ranked[1].requirement_matches[
        [r.category for r in ranked[1].requirement_matches].index("deadline")].explanation


def test_ineligible_ranks_below_potentially_eligible():
    p = profile(**{"geography": "Germany"})
    excluded = vopp([
        claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "only citizens of Kenya"),
        claim(ClaimCategory.FIELD, "Machine Learning"),
    ], name="Excluded", cid="c1")
    unknown_elig = vopp([claim(ClaimCategory.FIELD, "Machine Learning")],
                        name="Unknown elig", cid="c2")
    ranked = rank([SVC.match_one(p, excluded), SVC.match_one(p, unknown_elig)], p)
    assert ranked[0].eligibility_status != EligibilityStatus.INELIGIBLE
    assert ranked[1].eligibility_status == EligibilityStatus.INELIGIBLE


def test_ranking_deterministic_across_runs():
    p = profile(**{"geography": "Kenya"})
    opps = [opp_weak(), opp_full_funded(),
            vopp([claim(ClaimCategory.DEADLINE, "6 March 2026",
                        status=ClaimStatus.STALE)], name="Stale", cid="c3")]
    r1 = rank([SVC.match_one(p, o) for o in opps], p)
    r2 = rank([SVC.match_one(p, o) for o in reversed(opps)], p)
    assert [m.candidate_id for m in r1] == [m.candidate_id for m in r2]  # order-stable
    assert [m.compatibility_score for m in r1] == [m.compatibility_score for m in r2]
    assert [m.confidence_score for m in r1] == [m.confidence_score for m in r2]


# --- J. API ---------------------------------------------------------------------

def _seed(client, monkeypatch, verified_list, with_analysis=True, analysis=None):
    import backend.app.main as m
    sid = client.post("/api/session").json()["session_id"]
    s = m.sessions.get(sid)
    if with_analysis:
        s.data["profile_analysis"] = (analysis or profile()).model_dump(mode="json")
    s.data["verified"] = [v.model_dump(mode="json") for v in verified_list]
    return sid


def test_api_match_success_and_ranking(client, monkeypatch):
    sid = _seed(client, monkeypatch, [opp_weak(), opp_full_funded()],
                analysis=profile(**{"geography": "Kenya"}))
    r = client.post("/api/match", json={"session_id": sid})
    assert r.status_code == 200
    body = r.json()
    top = body["ranking"][0]
    assert top["opportunity"].startswith("Obscure")
    assert top["eligibility_status"] in ("eligible", "potentially_eligible")
    assert 0 <= top["compatibility_score"] <= 100 and 0 <= top["confidence_score"] <= 100
    assert "NOT guaranteed eligibility" in body["note"]
    import backend.app.main as m
    assert m.sessions.get(sid).data["matches"]


def test_api_match_missing_session(client):
    assert client.post("/api/match", json={"session_id": "nope"}).status_code == 404


def test_api_match_missing_analysis(client, monkeypatch):
    sid = _seed(client, monkeypatch, [opp_full_funded()], with_analysis=False)
    r = client.post("/api/match", json={"session_id": sid})
    assert r.status_code == 400 and "profile" in r.json()["error"]["message"]


def test_api_match_missing_verified(client, monkeypatch):
    sid = _seed(client, monkeypatch, [], analysis=profile())
    r = client.post("/api/match", json={"session_id": sid})
    assert r.status_code == 400 and "verify" in r.json()["error"]["message"]


def test_api_match_invalid_opportunity_id(client, monkeypatch):
    sid = _seed(client, monkeypatch, [opp_full_funded()])
    r = client.post("/api/match", json={"session_id": sid, "opportunity_ids": ["zzz"]})
    assert r.status_code == 400 and "zzz" in r.json()["error"]["message"]


def test_api_match_selected_opportunities(client, monkeypatch):
    sid = _seed(client, monkeypatch, [opp_full_funded(cid="c1"), opp_weak(cid="c2")],
                analysis=profile(**{"geography": "Kenya"}))
    r = client.post("/api/match", json={"session_id": sid, "opportunity_ids": ["c2"]})
    assert r.status_code == 200
    assert len(r.json()["ranking"]) == 1
    assert r.json()["ranking"][0]["candidate_id"] == "c2"


def test_api_match_session_isolation(client, monkeypatch):
    sid1 = _seed(client, monkeypatch, [opp_full_funded(cid="c1")],
                 analysis=profile(**{"geography": "Kenya"}))
    sid2 = _seed(client, monkeypatch, [opp_weak(cid="c9")],
                 analysis=profile(**{"geography": "Kenya"}))
    r1 = client.post("/api/match", json={"session_id": sid1, "opportunity_ids": ["c9"]})
    r2 = client.post("/api/match", json={"session_id": sid2})
    assert r1.status_code == 400                       # c9 not in session 1
    assert r2.json()["ranking"][0]["candidate_id"] == "c9"


def test_api_match_legacy_shape_still_works(client):
    r = client.post("/api/match", json={
        "requirements": [{"kind": "degree_by_date",
                          "description": "Bachelor's degree by August 2027."}],
        "profile": {"summary": "", "evidence": [
            {"kind": "degree_by_date", "value": "graduation July 2027"}],
            "goals": [], "constraints": []}})
    assert r.status_code == 200
    assert r.json()["assessments"][0]["status"] == "potential_match"


def test_api_match_bad_shape_rejected(client):
    r = client.post("/api/match", json={})
    assert r.status_code == 400
