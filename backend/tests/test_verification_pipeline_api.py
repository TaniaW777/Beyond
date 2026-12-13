"""Phase 2C tests J–K: end-to-end pipeline and API (deterministic fakes)."""
from backend.app.discovery.base import DiscoveryService
from backend.app.schemas import (ClaimCategory, ClaimStatus, OpportunityCandidate,
                                 SourceClassification)
from backend.app.verification.extract import EvidenceDraft, StaticEvidenceExtractor
from backend.app.verification.fetcher import FetchResult
from backend.app.verification.pipeline import VerificationService
from backend.tests.fakes import FakeSearch

OFFICIAL_PAGE = ("The AIMS AI for Science Master's is a fully funded programme "
                 "covering tuition, accommodation and travel. Applications close "
                 "6 March 2027. Applicants must hold a BSc in a STEM field.")

DRAFTS = [
    EvidenceDraft(category=ClaimCategory.FUNDING, value="fully funded",
                  snippet="fully funded programme covering tuition, accommodation and travel",
                  source_url="https://aims.ac.za/programmes"),
    EvidenceDraft(category=ClaimCategory.DEADLINE, value="6 March 2027",
                  snippet="Applications close 6 March 2027",
                  source_url="https://aims.ac.za/programmes"),
    EvidenceDraft(category=ClaimCategory.ACADEMIC_REQUIREMENTS, value="BSc in a STEM field",
                  snippet="Applicants must hold a BSc in a STEM field",
                  source_url="https://aims.ac.za/programmes"),
]


class FakeFetcher:
    def __init__(self, result):
        self.result = result

    def fetch(self, url):
        self.requested = url
        return self.result


def make_candidate(**kw):
    defaults = dict(name="AIMS AI for Science Master's",
                    url="https://aims.ac.za/programmes",
                    source="live_search", discovered_via="groq_browser_search",
                    candidate_id="c1")
    defaults.update(kw)
    return OpportunityCandidate(**defaults)


def make_service(fetcher):
    return VerificationService(fetcher=fetcher,
                               extractor=StaticEvidenceExtractor(DRAFTS))


# --- J. end-to-end ---

def test_end_to_end_candidate_to_verified_opportunity():
    svc = make_service(FakeFetcher(FetchResult(
        requested_url="https://aims.ac.za/programmes", final_url="https://aims.ac.za/programmes",
        status=200, content_type="text/html", text=OFFICIAL_PAGE)))
    v = svc.verify(make_candidate())
    assert v.candidate.name.startswith("AIMS")            # original candidate preserved
    assert v.source_classification == SourceClassification.OFFICIAL_PROGRAM
    assert v.overall_status == "verified"
    by_cat = {c.category: c for c in v.claims}
    assert by_cat[ClaimCategory.FUNDING].status == ClaimStatus.VERIFIED
    assert by_cat[ClaimCategory.DEADLINE].status == ClaimStatus.VERIFIED
    assert "fully funded" in by_cat[ClaimCategory.FUNDING].quote  # verbatim evidence
    assert v.evidence and all(e.snippet in OFFICIAL_PAGE for e in v.evidence)
    assert v.unresolved == ["eligibility", "application_url", "program_identity"]  # sought but not found
    assert v.candidate_id == "c1"


def test_no_url_candidate_survives_unverified_with_reason():
    v = make_service(FakeFetcher(None)).verify(make_candidate(url=None))
    assert v.overall_status == "unverified"
    assert v.claims == []
    assert "cannot fetch" in v.resolution_note
    assert len(v.unresolved) == 5


def test_unreachable_source_candidate_preserved():
    v = make_service(FakeFetcher(FetchResult(
        requested_url="https://aims.ac.za/x", status=404, error="HTTP 404"))).verify(make_candidate())
    assert v.overall_status == "unverified" and v.fetch_status == 404
    assert "Source fetch failed" in v.resolution_note


def test_empty_extraction_records_unresolved_not_failure():
    svc = VerificationService(
        fetcher=FakeFetcher(FetchResult(requested_url="u", final_url="u", status=200,
                                        content_type="text/html", text="irrelevant page")),
        extractor=StaticEvidenceExtractor([]))
    v = svc.verify(make_candidate())
    assert v.claims == [] and v.overall_status == "unverified"
    assert len(v.unresolved) == 5


def test_verify_many_respects_limit():
    svc = make_service(FakeFetcher(FetchResult(requested_url="u", final_url="u", status=200,
                                               content_type="text/html", text=OFFICIAL_PAGE)))
    results = svc.verify_many([make_candidate(candidate_id=f"c{i}") for i in range(5)], limit=2)
    assert len(results) == 2


def test_secondary_source_verified_claims_capped():
    v = make_service(FakeFetcher(FetchResult(
        requested_url="https://news.mak.ac.ug/x", final_url="https://news.mak.ac.ug/x",
        status=200, content_type="text/html", text=OFFICIAL_PAGE))).verify(
        make_candidate(url="https://news.mak.ac.ug/x"))
    assert v.source_classification == SourceClassification.SECONDARY_REPUTABLE
    assert all(c.status != ClaimStatus.VERIFIED for c in v.claims)


# --- K. API ---

def _seed_session(client, monkeypatch, candidates):
    import backend.app.main as m
    sid = client.post("/api/session").json()["session_id"]
    m.sessions.get(sid).data["candidates"] = [c.model_dump(mode="json") for c in candidates]
    # B6: verification takes only the run's selected candidates (a real
    # discovery run stores selected_ids; these tests seed the session directly)
    m.sessions.get(sid).data["selected_ids"] = [c.candidate_id for c in candidates]
    return sid


def test_api_verify_success(client, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m, "verification_service", make_service(FakeFetcher(FetchResult(
        requested_url="u", final_url="https://aims.ac.za/programmes", status=200,
        content_type="text/html", text=OFFICIAL_PAGE))))
    sid = _seed_session(client, monkeypatch, [make_candidate()])
    r = client.post("/api/verify", json={"session_id": sid, "limit": 3})
    assert r.status_code == 200
    body = r.json()
    v = body["verified"][0]
    assert v["overall_status"] == "verified"
    assert any(c["status"] == "verified" for c in v["claims"])
    assert body["note"].startswith("verification evidence-based")
    assert m.sessions.get(sid).data["verified"]


def test_api_verify_missing_session(client):
    assert client.post("/api/verify", json={"session_id": "nope"}).status_code == 404


def test_api_verify_no_candidates(client):
    sid = client.post("/api/session").json()["session_id"]
    r = client.post("/api/verify", json={"session_id": sid})
    assert r.status_code == 400 and "discover" in r.json()["error"]["message"]


def test_api_verify_selected_ids_only(client, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m, "verification_service", make_service(FakeFetcher(FetchResult(
        requested_url="u", final_url="u", status=200, content_type="text/html",
        text=OFFICIAL_PAGE))))
    sid = _seed_session(client, monkeypatch,
                        [make_candidate(candidate_id="c1"), make_candidate(candidate_id="c2")])
    r = client.post("/api/verify", json={"session_id": sid, "candidate_ids": ["c2"]})
    assert r.status_code == 200
    # B6 (spec rev 118 §8.2): a one-ID request answers {verified: object, cached}
    assert r.json()["verified"]["candidate_id"] == "c2"
    assert r.json()["cached"] is False
    assert [v["candidate_id"] for v in m.sessions.get(sid).data["verified"]] == ["c2"]


def test_api_verify_unknown_candidate_id_rejected(client):
    sid = _seed_session(client, None, [make_candidate()])
    r = client.post("/api/verify", json={"session_id": sid, "candidate_ids": ["zzz"]})
    assert r.status_code == 400 and "zzz" in r.json()["error"]["message"]


def test_api_verify_conflicts_exposed(client, monkeypatch):
    import backend.app.main as m
    from backend.app.verification.extract import EvidenceDraft, StaticEvidenceExtractor
    conflicting = [
        EvidenceDraft(category=ClaimCategory.DEADLINE, value="15 January 2027",
                      snippet="close 15 January 2027", source_url="https://aims.ac.za/a"),
        EvidenceDraft(category=ClaimCategory.DEADLINE, value="20 January 2027",
                      snippet="deadline 20 January 2027", source_url="https://aims.ac.za/a")]
    svc = VerificationService(
        fetcher=FakeFetcher(FetchResult(requested_url="u", final_url="u", status=200,
                                        content_type="text/html",
                                        text="close 15 January 2027 deadline 20 January 2027")),
        extractor=StaticEvidenceExtractor(conflicting))
    monkeypatch.setattr(m, "verification_service", svc)
    sid = _seed_session(client, monkeypatch, [make_candidate()])
    r = client.post("/api/verify", json={"session_id": sid})
    v = r.json()["verified"][0]
    assert v["overall_status"] == "conflicting"
    assert "deadline" in v["conflicts"]
    dl = next(c for c in v["claims"] if c["field"] == "deadline")
    assert dl["status"] == "conflicting" and dl["value"] is None


def test_api_verify_unverified_candidates_preserved(client, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m, "verification_service", make_service(FakeFetcher(FetchResult(
        requested_url="u", status=403, error="HTTP 403"))))
    sid = _seed_session(client, monkeypatch, [make_candidate()])
    r = client.post("/api/verify", json={"session_id": sid})
    assert r.status_code == 200
    v = r.json()["verified"][0]
    assert v["overall_status"] == "unverified"
    assert v["candidate"]["name"].startswith("AIMS")     # candidate not discarded
    assert v["resolution_note"]


def test_discover_assigns_stable_candidate_ids(client, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=FakeSearch(behavior="ok")))
    from backend.app.schemas import ProfileAnalysis
    sid = client.post("/api/session").json()["session_id"]
    m.sessions.get(sid).data["profile_analysis"] = ProfileAnalysis(
        goals=["funded ML Masters"],
        search_signals={"target_field": "ML/AI", "target_degree": "Master's",
                        "funding_requirement": "Fully funded"}).model_dump(mode="json")
    r = client.post("/api/discover", json={"session_id": sid})
    ids = [c["candidate_id"] for c in r.json()["candidates"]]
    assert ids and ids[0] == "c1" and len(set(ids)) == len(ids)
    # B5 (spec rev 118 7.1, 7.7): a second run starts a new generation, clears
    # the earlier candidates and numbers again from c1 (unique per generation)
    r2 = client.post("/api/discover", json={"session_id": sid})
    ids2 = [c["candidate_id"] for c in r2.json()["candidates"]]
    assert ids2 and ids2[0] == "c1" and len(set(ids2)) == len(ids2)
    assert r2.json()["generation"] == r.json()["generation"] + 1
    assert [c["candidate_id"] for c in m.sessions.get(sid).data["candidates"]] == ids2
