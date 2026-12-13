"""Phase 2B B5 — candidate selection and discovery runs as generations (spec
rev 118 §7.1–7.3, §12.1 B5). Deterministic; no network, no Groq."""
import random

import pytest

from backend.app.discovery.selection import (relevance_hits, select_for_verification,
                                             source_quality)
from backend.app.schemas import OpportunityCandidate, SearchIntent

INTENT = SearchIntent(target_fields=["Data Science"], target_degree="Master's",
                      geography="Kenya", funding_requirement="fully funded")
ORDER = ["funding", "broad", "lesser_known", "institutional", "fellowship"]


def cand(n, url="https://example.org/p{n}", name="Programme {n}", source="live_search",
         themes=("broad",), raw="", org=None):
    return OpportunityCandidate(
        candidate_id=f"c{n}", name=name.format(n=n), organization=org,
        url=url.format(n=n) if url else None, source=source,
        found_in_queries=list(themes), raw_details=raw)


# --- relevance_hits ---------------------------------------------------------------

def test_relevance_counts_distinct_intent_terms_whole_word():
    c = cand(1, name="Fully funded Master's in Data Science", raw="Open to Kenya applicants")
    assert relevance_hits(c, INTENT) == 4                 # field, degree, geography, funding
    assert relevance_hits(cand(2, name="Data Sciences and Mastery"), INTENT) == 0  # whole words
    assert relevance_hits(cand(3, name="DATA SCIENCE scholarship"), INTENT) == 2   # case-insensitive


def test_relevance_capped_at_four():
    intent = SearchIntent(target_fields=["ML", "AI", "Data"], target_degree="MSc",
                          geography="Kenya", funding_requirement="full")
    c = cand(1, name="ML AI Data MSc Kenya scholarship")
    assert relevance_hits(c, intent) == 4


def test_funding_words_count_only_with_a_funding_requirement():
    c = cand(1, name="Scholarship for anyone")
    assert relevance_hits(c, INTENT) == 1
    assert relevance_hits(c, SearchIntent(target_fields=["x"])) == 0


def test_source_quality_ranks():
    assert source_quality("https://www.harvard.edu/x") == 3        # official
    assert source_quality("https://blog.example.org/post") == 2    # secondary reputable
    assert source_quality("https://randomsite.net/x") == 1         # unknown
    assert source_quality("https://www.mastersportal.com/x") == 0  # aggregator


# --- ordering and each tie-break ------------------------------------------------------

def ids(cands, intent=INTENT, order=ORDER, k=5):
    return select_for_verification(cands, intent, order, k).selected_ids


def test_relevance_decides_first():
    a = cand(1, name="Unrelated")
    b = cand(2, name="Data Science Master's")
    assert ids([a, b]) == ["c2", "c1"]


def test_more_query_themes_breaks_relevance_ties():
    a = cand(1, themes=["broad"])
    b = cand(2, themes=["broad", "funding"])
    assert ids([a, b]) == ["c2", "c1"]


def test_source_quality_breaks_theme_ties():
    a = cand(1, url="https://randomsite.net/a")
    b = cand(2, url="https://www.uni.ac.za/b")
    assert ids([a, b]) == ["c2", "c1"]


def test_origin_breaks_quality_ties():
    a = cand(1, source="curated_source", url="https://x1.example.net/")
    b = cand(2, source="user_provided", url="https://x2.example.net/")
    c = cand(3, source="live_search", url="https://x3.example.net/")
    assert ids([a, b, c]) == ["c3", "c2", "c1"]


def test_best_theme_position_breaks_origin_ties():
    a = cand(1, themes=["fellowship"], url="https://a.example.net/")
    b = cand(2, themes=["funding"], url="https://b.example.net/")
    assert ids([a, b]) == ["c2", "c1"]


def test_candidate_number_is_the_last_stable_tie_break():
    cs = [cand(n, url="https://h{n}.example.net/") for n in (3, 1, 2)]
    assert ids(cs) == ["c1", "c2", "c3"]


def test_selection_is_deterministic_regardless_of_input_order():
    rng = random.Random(5)
    cs = [cand(n, url=f"https://h{n % 4}.example.net/{n}", themes=rng.sample(ORDER, 2),
               name=rng.choice(["Data Science", "Master's", "Other {n}"]))
          for n in range(1, 13)]
    first = ids(cs)
    for _ in range(20):
        shuffled = cs[:]
        rng.shuffle(shuffled)
        assert ids(shuffled) == first


# --- limits and variety -----------------------------------------------------------------

def test_at_most_five_and_k_respected():
    cs = [cand(n, url="https://h{n}.example.net/") for n in range(1, 10)]
    assert len(ids(cs)) == 5
    assert len(ids(cs, k=3)) == 3
    assert len(ids(cs, k=50)) == 5                          # never more than 5


def test_candidates_without_url_are_left_out_and_counted():
    cs = [cand(1, url=None), cand(2), cand(3, url=None)]
    sel = select_for_verification(cs, INTENT, ORDER)
    assert sel.selected_ids == ["c2"] and sel.unchecked_without_url == 2


def test_at_most_two_per_host_www_removed():
    cs = [cand(1, url="https://www.big.example.org/1", name="Data Science 1"),
          cand(2, url="https://big.example.org/2", name="Data Science 2"),
          cand(3, url="https://www.big.example.org/3", name="Data Science 3"),
          cand(4, url="https://other.example.org/4"),
          cand(5, url="https://third.example.org/5")]
    assert ids(cs, k=4) == ["c1", "c2", "c4", "c5"]         # c3 is a 3rd from big.example.org
    # with k=5 only 4 candidates fit the host rule, so c3 fills the last place;
    # the result keeps the sorted order
    assert ids(cs, k=5) == ["c1", "c2", "c3", "c4", "c5"]


def test_host_rule_fills_remaining_places_in_sorted_order():
    cs = [cand(n, url="https://only.example.org/{n}") for n in range(1, 5)]
    assert ids(cs) == ["c1", "c2", "c3", "c4"]               # not enough other hosts


def test_empty_input():
    sel = select_for_verification([], INTENT, ORDER)
    assert sel.selected_ids == [] and sel.unchecked_without_url == 0


def test_identical_candidates_are_not_confused():
    a = cand(1, url="https://same.example.org/x")
    b = a.model_copy()
    b.candidate_id = "c2"
    assert ids([a, b]) == ["c1", "c2"]


# --- discovery runs through the API (§7.1) ------------------------------------------------

@pytest.fixture()
def seeded(client, monkeypatch):
    import backend.app.main as m
    from backend.app.discovery.base import DiscoveryService
    from backend.tests.fakes import FakeSearch
    from backend.tests.test_discovery_2b import FULL_SIG, make_analysis
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=FakeSearch()))
    sid = client.post("/api/session").json()["session_id"]
    s = m.sessions.get(sid)
    s.data["profile_analysis"] = make_analysis(**FULL_SIG).model_dump(mode="json")
    return m, s


DISCOVER_FIELDS = {"status", "generation", "fallback_used", "fallback_provider",
                   "degraded_reason", "search_intent", "queries", "query_runs",
                   "tokens_spent", "slot_busy", "retry_after_s", "shared_budget_exhausted",
                   "selected_ids", "unchecked_without_url", "candidates", "note"}


def test_discover_returns_and_stores_selection(client, seeded):
    m, s = seeded
    b = client.post("/api/discover", json={"session_id": s.id}).json()
    assert set(b) == DISCOVER_FIELDS
    assert 1 <= len(b["selected_ids"]) <= 5
    assert set(b["selected_ids"]) <= {c["candidate_id"] for c in b["candidates"]}
    assert s.data["selected_ids"] == b["selected_ids"]
    assert s.data["unchecked_without_url"] == b["unchecked_without_url"] == 0
    summary = client.get(f"/api/session/{s.id}").json()["discovery"]
    assert summary["status"] == "success"
    assert summary["selected_ids"] == b["selected_ids"]
    assert summary["unchecked_without_url"] == 0
    # DQ6 exposes the complete persisted provenance record in the summary.
    assert summary["provenance_available"] is True
    assert summary["complete"] is True
    assert summary["query_runs"] == b["query_runs"]
    assert summary["selection_statistics"]["selected_ids"] == b["selected_ids"]
    assert set(summary) == {
        "status", "selected_ids", "unchecked_without_url", "provenance_available",
        "complete", "provider", "fallback_used", "fallback_provider",
        "degraded_reason", "shared_budget_exhausted", "slot_busy",
        "discovery_timestamp", "queries", "query_runs", "tokens_spent",
        "candidate_count", "selection_statistics", "objectives",
        "unsearched_objective_ids", "unresolved_objective_ids",
        "failed_query_indices", "failed_query_categories",
        "unattempted_query_indices", "limitations",
    }


def test_no_candidates_response_has_the_same_fields(client, seeded):
    from backend.app.schemas import ProfileAnalysis
    m, s = seeded
    s.data["profile_analysis"] = ProfileAnalysis().model_dump(mode="json")
    b = client.post("/api/discover", json={"session_id": s.id}).json()
    assert b["status"] == "no_candidates" and set(b) == DISCOVER_FIELDS
    assert b["selected_ids"] == [] and b["candidates"] == [] and b["slot_busy"] is False
    assert b["retry_after_s"] is None and b["shared_budget_exhausted"] is False


def test_refresh_starts_a_new_generation_and_invalidates_old_ids(client, seeded):
    m, s = seeded
    first = client.post("/api/discover", json={"session_id": s.id}).json()
    s.data.update(verified=[{"candidate_id": "c1"}], matches=[{"m": 1}],
                  report={"entries": []}, action_plan={"overview": {}},
                  chat=[{"role": "user", "content": "hi"}])
    second = client.post("/api/discover", json={"session_id": s.id}).json()
    assert second["generation"] == first["generation"] + 1
    for key in ("verified", "matches", "report", "action_plan"):
        assert key not in s.data
    assert s.data["chat"] == []
    # a request still carrying the previous run's generation is refused
    r = client.post("/api/verify", json={"session_id": s.id, "generation": first["generation"],
                                         "candidate_ids": first["selected_ids"][:1]})
    assert r.status_code == 409 and r.json()["error"]["code"] == "stale_generation"


def test_failed_discovery_admission_does_not_start_a_generation(client, seeded, monkeypatch):
    from backend.app import limits
    m, s = seeded
    lim = limits.Limiter(clock=limits.FakeClock(1_000.0))
    monkeypatch.setattr(limits, "_limiter", lim)
    for _ in range(2):
        assert client.post("/api/discover", json={"session_id": s.id}).status_code == 200
    gen = s.generation
    s.data["verified"] = [{"candidate_id": "c1"}]
    r = client.post("/api/discover", json={"session_id": s.id})   # 3rd per session: 429
    assert r.status_code == 429
    assert s.generation == gen and s.data["verified"] == [{"candidate_id": "c1"}]
