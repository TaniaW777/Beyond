"""DQ6 discovery provenance persistence and report traceability."""
import json

from backend.app.discovery.base import (
    DiscoveryResult,
    DiscoveryService,
    ProviderRateLimitError,
    ProviderServerError,
)
from backend.app.reporting.generator import ReportGenerator
from backend.app.schemas import (
    DiscoveryStatus,
    Objective,
    OpportunityCandidate,
)
from backend.tests.test_discovery_2b import FULL_SIG, make_analysis
from backend.tests.test_reporting_2e import SVC, full_opp, profile
from backend.tests.test_retrieval import pipeline, run_full_journey  # noqa: F401


class ScriptedSearch:
    name = "scripted_search"

    def __init__(self, *, failure_at=None, failure=None):
        self.failure_at = failure_at
        self.failure = failure
        self.calls = 0
        self.last_retry_count = 0

    def available(self):
        return True

    def discover(self, query, *, max_results=8):
        index = self.calls
        self.calls += 1
        if index == self.failure_at:
            raise self.failure
        is_internship = "internship" in query.lower()
        candidate = OpportunityCandidate(
            name="Research Internship" if is_internship else "ML Scholarship",
            url=f"https://example.org/opportunity-{index}",
            source="live_search",
            discovered_via=self.name,
        )
        return DiscoveryResult(
            candidates=[candidate],
            live_search_used=True,
            provider=self.name,
            tokens_spent=123,
        )


class FakeFallback:
    name = "fake_curated"

    def available(self):
        return True

    def discover(self, query, *, max_results=8):
        return DiscoveryResult(
            candidates=[OpportunityCandidate(
                name="Curated Scholarship",
                url="https://curated.example.org/opportunity",
                source="curated_source",
                discovered_via=self.name,
            )],
            provider=self.name,
        )


def _session(client, analysis=None):
    import backend.app.main as main

    session_id = client.post("/api/session").json()["session_id"]
    session = main.sessions.get(session_id)
    session.data["profile_analysis"] = (
        analysis or make_analysis(**FULL_SIG)
    ).model_dump(mode="json")
    return session_id, session


def _two_objective_analysis():
    analysis = make_analysis(**FULL_SIG)
    analysis.search_signals.objectives = [
        Objective(id="o1", type="scholarship", field="ML/AI"),
        Objective(id="o2", type="internship", field="ML/AI"),
    ]
    return analysis


def test_successful_discovery_persists_objective_query_candidate_links(
    client, monkeypatch
):
    import backend.app.main as main

    provider = ScriptedSearch()
    monkeypatch.setattr(main, "discovery", DiscoveryService(primary=provider))
    session_id, session = _session(client, _two_objective_analysis())

    response = client.post("/api/discover", json={"session_id": session_id})
    assert response.status_code == 200
    discovery = session.data["discovery"]
    summary = client.get(f"/api/session/{session_id}").json()["discovery"]

    assert discovery["provenance_version"] == 1
    assert discovery["complete"] is True
    assert discovery["provider"] == {"name": provider.name, "available": True}
    assert discovery["query_runs"] == response.json()["query_runs"]
    assert discovery["candidate_count"] == len(response.json()["candidates"])
    assert summary["provenance_available"] is True
    assert summary["query_runs"] == discovery["query_runs"]

    by_id = {item["id"]: item for item in discovery["objectives"]}
    assert by_id["o1"]["query_indices"]
    assert by_id["o2"]["query_indices"]
    assert by_id["o1"]["found_candidate_ids"]
    assert by_id["o2"]["found_candidate_ids"]
    for candidate in session.data["candidates"]:
        assert candidate["found_in_queries"]


def test_partial_discovery_persists_retry_and_safe_error_diagnostics(
    client, monkeypatch
):
    import backend.app.main as main

    secret = "gsk_sensitive-provider-token"
    provider = ScriptedSearch(
        failure_at=1,
        failure=ProviderRateLimitError(f"429: {secret}"),
    )
    provider.last_retry_count = 1
    monkeypatch.setattr(main, "discovery", DiscoveryService(primary=provider))
    session_id, session = _session(client)

    response = client.post("/api/discover", json={"session_id": session_id})
    assert response.status_code == 200
    persisted = session.data["discovery"]["query_runs"]
    failed = next(item for item in persisted if item["status"] == "quota_exhausted")

    assert session.data["discovery"]["status"] == DiscoveryStatus.PARTIAL.value
    assert session.data["discovery"]["complete"] is False
    assert failed["retry_count"] == 1
    assert failed["http_status"] == 429
    assert failed["error_category"] == "rate_limited"
    assert secret not in json.dumps(session.data["discovery"])
    assert session.data["discovery"]["failed_query_categories"] == ["rate_limited"]


def test_all_queries_failed_persists_failure_and_fallback_provenance(
    client, monkeypatch
):
    import backend.app.main as main

    class BrokenSearch(ScriptedSearch):
        def discover(self, query, *, max_results=8):
            raise ProviderServerError("provider failed", http_status=503)

    provider = BrokenSearch()
    fallback = FakeFallback()
    monkeypatch.setattr(
        main, "discovery", DiscoveryService(primary=provider, fallback=fallback)
    )
    session_id, session = _session(client)

    response = client.post("/api/discover", json={"session_id": session_id})
    assert response.status_code == 200
    discovery = session.data["discovery"]

    assert discovery["status"] == DiscoveryStatus.FALLBACK_SUCCESS.value
    assert discovery["complete"] is False
    assert discovery["fallback_used"] is True
    assert discovery["fallback_provider"] == fallback.name
    assert discovery["failed_query_categories"] == ["server_error"]
    assert any(
        candidate["source"] == "curated_source"
        for candidate in session.data["candidates"]
    )


def test_legacy_session_summary_keeps_unknown_provenance_explicit(client):
    import backend.app.main as main

    session_id, session = _session(client)
    session.data["discovery"] = {"status": "success", "excluded_wrong_type": 0}

    summary = client.get(f"/api/session/{session_id}").json()["discovery"]
    assert summary["status"] == "success"
    assert summary["provenance_available"] is False
    assert summary["complete"] is None
    assert summary["fallback_used"] is None
    assert summary["query_runs"] is None
    assert main.sessions.get(session_id) is session


def test_discovery_provenance_is_included_in_r1_snapshot_and_restore(
    client, pipeline
):
    import backend.app.main as main

    session_id, generation, _ = run_full_journey(client)
    session = main.sessions.get(session_id)
    snapshot = session.data["last_good"]["data"]["discovery"]
    assert snapshot["provenance_version"] == 1
    assert snapshot["query_runs"]

    profile_response = client.post(
        "/api/profile",
        json={"session_id": session_id, "profile": {
            "immediate_priority": "A fully funded Master's in ML/AI",
        }},
    )
    assert profile_response.status_code == 200
    assert "discovery" not in session.data

    restored = client.post(f"/api/session/{session_id}/restore-results")
    assert restored.status_code == 200
    assert session.data["discovery"] == snapshot
    assert restored.json()["discovery"]["query_runs"] == snapshot["query_runs"]


def test_skipped_rate_limited_status_survives_session_and_summary(client, monkeypatch):
    import backend.app.main as main

    provider = ScriptedSearch(
        failure_at=1, failure=ProviderRateLimitError("429 rate limited")
    )
    monkeypatch.setattr(main, "discovery", DiscoveryService(primary=provider))
    session_id, session = _session(client, _two_objective_analysis())

    assert client.post("/api/discover", json={"session_id": session_id}).status_code == 200
    persisted = session.data["discovery"]["query_runs"]
    assert any(run["status"] == "skipped_rate_limited" for run in persisted)
    assert all(run["attempts"] == 0 for run in persisted if run["status"] == "skipped_rate_limited")
    summary = client.get(f"/api/session/{session_id}").json()["discovery"]
    assert summary["provenance_available"] is True
    assert summary["query_runs"] == persisted


def test_report_preserves_source_objectives_query_themes_and_partial_limits():
    opportunity = full_opp()
    opportunity.candidate.source = "curated_source"
    opportunity.candidate.found_in_queries = ["scholarship:funded"]
    match = SVC.match_one(profile(), opportunity)
    match.objective_ids = ["o1"]
    discovery = {
        "provenance_version": 1,
        "status": "partial",
        "complete": False,
        "fallback_used": True,
        "failed_query_indices": [1],
        "failed_query_categories": ["server_error"],
        "unresolved_objective_ids": ["o2"],
        "selection_statistics": {"excluded_wrong_type": 2},
        "query_runs": [{
            "query_index": 0,
            "theme": "scholarship:funded",
            "objective_id": "o1",
        }],
    }

    report = ReportGenerator().generate(
        profile(), [match], [opportunity], discovery=discovery
    )
    entry = report.entries[0]

    assert entry.objective_ids == ["o1"]
    assert entry.origin == "curated_source"
    assert entry.query_themes == ["scholarship:funded"]
    assert entry.query_indices == [0]
    assert report.overview.discovery_complete is False
    assert report.overview.discovery_status == "partial"
    assert report.overview.failed_query_indices == [1]
    assert report.overview.failed_query_categories == ["server_error"]
    assert report.overview.fallback_used is True
    assert report.overview.unresolved_objective_ids == ["o2"]
    assert report.overview.excluded_wrong_type == 2
    assert report.overview.generation_status == "partial"
    assert any("incomplete" in limitation for limitation in report.overview.limitations)


def test_api_report_marks_partial_discovery_and_traces_entries(
    client, pipeline, monkeypatch
):
    """End-to-end: a real partial discovery flows through POST /api/report.

    The report must announce that provenance was available but incomplete, and
    each entry must carry the source, query themes and query indices that found
    it. Only fakes are used (no network, no Groq).
    """
    import backend.app.main as main
    from backend.tests.fakes import FakeSearch

    # First query succeeds, the second hits the provider quota -> partial run.
    monkeypatch.setattr(
        main, "discovery", DiscoveryService(primary=FakeSearch(quota_after=1))
    )
    _, _, out = run_full_journey(client)
    discover = out["discover"]
    overview = out["report"]["overview"]

    assert discover["status"] == DiscoveryStatus.PARTIAL.value
    assert overview["discovery_metadata_available"] is True
    assert overview["discovery_status"] == DiscoveryStatus.PARTIAL.value
    assert overview["discovery_complete"] is False
    assert overview["generation_status"] == "partial"

    failed_indices = [
        run["query_index"] for run in discover["query_runs"]
        if run["status"] not in ("ok", "no_results")
    ]
    assert failed_indices
    assert overview["failed_query_indices"] == failed_indices
    assert overview["failed_query_categories"] == ["quota_exhausted", "rate_limited"]
    # skipped queries carry the rate-limit category and their indices are not
    # counted as unattempted in provenance.
    assert [r["query_index"] for r in discover["query_runs"]] == list(
        range(len(discover["queries"])))
    assert any("incomplete" in text.lower()
               for text in overview["limitations"])

    entries = out["report"]["entries"]
    assert entries
    for entry in entries:
        assert entry["origin"] == "live_search"
        assert entry["query_themes"]
        assert entry["query_indices"]


def test_report_marks_missing_discovery_metadata_as_unknown():
    opportunity = full_opp()
    match = SVC.match_one(profile(), opportunity)

    report = ReportGenerator().generate(profile(), [match], [opportunity])

    assert report.overview.discovery_metadata_available is False
    assert report.overview.discovery_complete is None
    assert report.overview.fallback_used is None
    assert report.overview.failed_query_categories is None
    assert report.overview.generation_status == "partial"
    assert any("could not be established" in limitation
               for limitation in report.overview.limitations)
