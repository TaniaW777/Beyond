"""DQ8: curated fallback remains type-aware, labelled and honest."""
from backend.app.discovery.base import DiscoveryResult, DiscoveryService
from backend.app.discovery.selection import select_for_verification
from backend.app.matching.scoring import MatchingService
from backend.app.planning.generator import ActionPlanGenerator
from backend.app.reporting.generator import ReportGenerator
from backend.app.schemas import ClaimCategory, Objective, OpportunityCandidate, SearchIntent
from backend.tests.test_matching_2d import claim, profile, vopp
from backend.tests.test_advisor_2g import build_context_parts
from backend.app.advisor.context import build_advisor_context
import json


class _ScriptedPrimary:
    name = "scripted_primary"

    def __init__(self, fail_at=None):
        self.fail_at = fail_at
        self.calls = 0

    def available(self):
        return True

    def discover(self, query, *, max_results=8):
        idx = self.calls
        self.calls += 1
        if idx == self.fail_at:
            from backend.app.discovery.base import ProviderServerError
            raise ProviderServerError("simulated provider outage")
        return DiscoveryResult(
            candidates=[OpportunityCandidate(
                name=f"Live Opportunity {idx}", url=f"https://example.org/live{idx}",
                source="live_search", discovered_via=self.name)],
            live_search_used=True, provider=self.name, tokens_spent=10)


class _CuratedFallback:
    name = "opportunities_for_youth"

    def available(self):
        return True

    def discover(self, query, *, max_results=8):
        return DiscoveryResult(
            candidates=[OpportunityCandidate(
                name="Curated Internship Lead",
                url="https://example.org/curated-internship",
                source="curated_source", discovered_via=self.name)],
            provider=self.name)


def test_excluded_reason_is_recorded_only_for_wrong_type_candidates():
    obj = Objective(id="o1", type="internship", field="ML", horizon="now")
    intent = SearchIntent(objectives=[obj])
    wrong = OpportunityCandidate(
        candidate_id="c1", name="Scholarship Only", url="https://example.org/scholarship",
        source="curated_source", discovered_via="opportunities_for_youth",
        raw_details="A fully funded master's scholarship")
    right = OpportunityCandidate(
        candidate_id="c2", name="Software Engineering Internship",
        url="https://example.org/internship", source="curated_source",
        discovered_via="opportunities_for_youth", raw_details="A paid summer internship")

    selection = select_for_verification([wrong, right], intent, ["internship:direct"])

    assert selection.selected_ids == ["c2"]
    assert wrong.excluded_reason == "wrong_type"
    assert right.excluded_reason is None
    assert "wrong_type" in json.dumps(wrong.model_dump(mode="json"))


def test_fallback_not_used_for_a_partial_run():
    primary = _ScriptedPrimary(fail_at=1)
    fallback = _CuratedFallback()
    svc = DiscoveryService(primary=primary, fallback=fallback)
    result = svc.discover_run([
        {"theme": "internship:direct", "query": "q0"},
        {"theme": "internship:field", "query": "q1"},
    ])
    assert result.status.value == "partial"
    assert result.fallback_used is False
    assert all(c.source == "live_search" for c in result.candidates)


def test_fallback_used_on_total_failure_and_labelled_in_report_and_advisor():
    primary = _ScriptedPrimary(fail_at=0)
    fallback = _CuratedFallback()
    svc = DiscoveryService(primary=primary, fallback=fallback)
    result = svc.discover_run([{"theme": "internship:direct", "query": "q0"}])

    assert result.status.value == "fallback_success"
    assert result.fallback_used is True
    assert result.fallback_provider == fallback.name
    assert all(c.source == "curated_source" for c in result.candidates)

    p, verified, matches, _, plan = build_context_parts()
    discovery = {"provenance_version": 1, "status": result.status.value,
                 "complete": False, "fallback_used": True,
                 "fallback_provider": fallback.name, "failed_query_categories": ["server_error"],
                 "selection_statistics": {"excluded_wrong_type": 0},
                 "limitations": ["A curated fallback was used; those leads are not live-search results."]}
    report = ReportGenerator().generate(p, matches, verified, discovery=discovery)
    assert any("fallback" in x.lower() for x in report.overview.limitations)
    assert report.overview.fallback_used is True
    body = json.loads(build_advisor_context(p, verified, matches, report, plan,
                                            discovery=discovery).split("\n")[2])
    assert body["discovery_2b"]["fallback_used"] is True
    assert body["discovery_2b"]["fallback_provider"] == fallback.name


def test_fallback_origin_is_not_presented_as_verified():
    v = vopp([claim(ClaimCategory.FUNDING, "fully funded")], name="Curated Lead", cid="c1")
    v.candidate.source = "curated_source"
    m = MatchingService().match_one(profile(), v)
    report = ReportGenerator().generate(profile(), [m], [v])
    assert report.entries[0].origin == "curated_source"
    assert report.overview.generation_status == "partial"   # no provenance supplied
