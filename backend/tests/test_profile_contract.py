"""Phase 2B B1 — the profile contract (spec rev 118 §4.1–4.3, §12.1 B1):
immediate_priority, normalization, caps, the server minimum rule (422
empty_profile), the priority copied onto the analysis from the request, and
SearchIntent.primary_goal. D7: a session created by a failed first submission
is removed. No Groq: every LLM is a fake."""
import json

import pytest
from pydantic import ValidationError

from backend.app.llm.base import LLMChain
from backend.app.schemas import (ProfileAnalysis, ProfileInput, SearchIntent,
                                 is_valid_priority, normalize_text)
from backend.tests.fakes import FakeLLM
from backend.tests.test_api import _good_analysis_json

PRIORITY = "A funded Master's in data science"


# --- immediate_priority rule (§4.2) -------------------------------------------------

@pytest.mark.parametrize("value", [
    PRIORITY,
    "Research internship",                 # exactly 2 words, 19 characters
    "Funded MSc in ML, 2027 intake",
    "Une bourse de master",                 # letters beyond ASCII count as words
])
def test_valid_priority_accepted(value):
    assert ProfileInput(immediate_priority=value).immediate_priority == value


@pytest.mark.parametrize("value", [
    "MSc ML",                               # under 10 characters
    "Scholarships",                         # one word
    "MSc 2027 2028 2029",                   # one word of letters; digits don't count
    "a b c d e f g h",                      # no word of 2+ letters
    "x" * 501,                              # over 500
])
def test_invalid_priority_rejected(value):
    with pytest.raises(ValidationError) as e:
        ProfileInput(immediate_priority=value)
    assert e.value.errors()[0]["loc"] == ("immediate_priority",)


def test_priority_is_optional_on_the_server():
    assert ProfileInput(country="Kenya").immediate_priority is None
    assert ProfileInput(immediate_priority="   ").immediate_priority is None


def test_priority_length_checked_after_normalization():
    padded = "  " + "a" * 2 + " " + "b" * 495 + "  \n\n\n "
    assert len(ProfileInput(immediate_priority=padded).immediate_priority) == 498


# --- normalization (§4.3) -------------------------------------------------------------

def test_normalize_text_rules():
    assert normalize_text("  hello  ") == "hello"
    assert normalize_text("a\x00b\x07c\x1bd\x7fe\x85f") == "abcdef"   # control characters
    assert normalize_text("tab\tkept\nnewline kept") == "tab\tkept\nnewline kept"
    assert normalize_text("one\n\n\n\n\ntwo\n\nthree") == "one\n\ntwo\n\nthree"
    assert normalize_text("windows\r\nline") == "windows\nline"         # \r is a control char
    assert normalize_text("   \n\t  ") is None
    assert normalize_text("") is None


def test_every_string_field_is_normalized():
    p = ProfileInput(personal_story_background="  my story\x00\n\n\n\nmore  ",
                     country="", field_of_study="  CS ", career_goals=["  goal  ", "", "  "],
                     target_fields_specializations=["\x07ML", "  "])
    assert p.personal_story_background == "my story\n\nmore"
    assert p.country is None
    assert p.field_of_study == "CS"
    assert p.career_goals == ["goal"]                    # empty items dropped
    assert p.target_fields_specializations == ["ML"]


def test_long_career_goal_is_never_split():
    goal = "In ten years I want to lead climate research. " * 40   # ~1,840 characters
    p = ProfileInput(career_goals=[goal])
    assert p.career_goals == [goal.strip()]


# --- caps (§4.1, §4.3) -----------------------------------------------------------------

@pytest.mark.parametrize("field,ok,too_long", [
    ("personal_story_background", 6_000, 6_001),       # §4.1: the story
    ("country", 2_000, 2_001),                          # generic string cap
    ("academic_record", 2_000, 2_001),
])
def test_string_caps(field, ok, too_long):
    assert len(getattr(ProfileInput(**{field: "a" * ok}), field)) == ok
    with pytest.raises(ValidationError) as e:
        ProfileInput(**{field: "a" * too_long})
    assert e.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize("field,item_cap", [
    ("career_goals", 2_000),                            # §4.1: one item up to 2,000
    ("target_fields_specializations", 500),             # generic item cap
    ("technical_skills", 500),
])
def test_list_caps(field, item_cap):
    ProfileInput(**{field: ["a" * item_cap] * 20})
    with pytest.raises(ValidationError):
        ProfileInput(**{field: ["a" * (item_cap + 1)]})
    with pytest.raises(ValidationError):
        ProfileInput(**{field: ["x"] * 21})


def test_unknown_fields_are_still_ignored():
    """Unchanged ProfileInput behavior: extra keys don't fail validation."""
    assert ProfileInput(**{"country": "Kenya", "not_a_field": "x"}).country == "Kenya"


# --- server minimum rule (§4.3) -----------------------------------------------------

@pytest.mark.parametrize("profile", [{}, {"country": "  "}, {"career_goals": ["", " "]},
                                     {"personal_story_background": "\x00\n\n"}])
def test_empty_profile_is_422_empty_profile(client, profile):
    import backend.app.main as m
    before = m.sessions.count()
    r = client.post("/api/profile", json={"session_id": None, "profile": profile})
    assert r.status_code == 422
    assert r.json() == {"error": {
        "code": "empty_profile",
        "message": "Tell us what you're looking for right now. One sentence is enough.",
        "retryable": False, "detail": {}}}
    assert m.sessions.count() == before                  # no session created


def test_empty_profile_consumes_no_limits(client, monkeypatch):
    from backend.app import limits
    lim = limits.Limiter(clock=limits.FakeClock(1_000.0))
    monkeypatch.setattr(limits, "_limiter", lim)
    r = client.post("/api/profile", json={"session_id": None, "profile": {}})
    assert r.status_code == 422
    ks = lim.snapshot().ip_store["testclient"]
    assert set(ks.bufs) == {"general"}                    # group 2 never ran


def test_invalid_field_is_a_validation_422(client):
    r = client.post("/api/profile", json={"session_id": None,
                                          "profile": {"immediate_priority": "short"}})
    assert r.status_code == 422
    err = r.json()["error"]                                # B7 envelope (spec 8.1)
    assert err["code"] == "validation_error"
    assert list(err["detail"]["fields"]) == ["profile.immediate_priority"]


def test_priority_alone_is_enough(client, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m.analyzer, "chain",
                        LLMChain([FakeLLM("fake", content=_good_analysis_json())]))
    r = client.post("/api/profile", json={"session_id": None,
                                          "profile": {"immediate_priority": PRIORITY}})
    assert r.status_code == 200


# --- the priority flows through (§4.2) ---------------------------------------------

def test_priority_copied_from_request_not_from_model(client, monkeypatch):
    import backend.app.main as m
    model_out = json.loads(_good_analysis_json())
    model_out["immediate_priority"] = "something the model made up"
    monkeypatch.setattr(m.analyzer, "chain",
                        LLMChain([FakeLLM("fake", content=json.dumps(model_out))]))
    r = client.post("/api/profile", json={"session_id": None, "profile": {
        "immediate_priority": "  " + PRIORITY + "  ", "country": "Kenya"}})
    assert r.status_code == 200
    body = r.json()
    assert body["analysis"]["immediate_priority"] == PRIORITY       # normalized
    stored = m.sessions.get(body["session_id"]).data
    assert stored["profile"]["immediate_priority"] == PRIORITY
    assert stored["profile_analysis"]["immediate_priority"] == PRIORITY
    # without a priority in the request, the model's value never survives
    r = client.post("/api/profile", json={"session_id": None, "profile": {"country": "Kenya"}})
    assert r.json()["analysis"]["immediate_priority"] is None


def test_priority_becomes_search_intent_primary_goal():
    a = ProfileAnalysis(goals=["A stated goal"], immediate_priority=PRIORITY)
    assert SearchIntent.from_analysis(a).primary_goal == PRIORITY
    # the existing fallbacks are unchanged
    assert SearchIntent.from_analysis(ProfileAnalysis(goals=["A stated goal"])) \
        .primary_goal == "A stated goal"
    sig = {"target_degree": "Master's", "target_field": "ML"}
    assert SearchIntent.from_analysis(ProfileAnalysis(search_signals=sig)) \
        .primary_goal == "Master's ML opportunities"


def test_priority_reaches_discovery_queries(client, monkeypatch):
    """End to end: profile -> stored analysis -> /api/discover's search intent."""
    import backend.app.main as m
    from backend.app.discovery.base import DiscoveryService
    from backend.tests.fakes import FakeSearch
    monkeypatch.setattr(m.analyzer, "chain",
                        LLMChain([FakeLLM("fake", content=_good_analysis_json())]))
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=FakeSearch()))
    sid = client.post("/api/profile", json={"session_id": None, "profile": {
        "immediate_priority": PRIORITY}}).json()["session_id"]
    r = client.post("/api/discover", json={"session_id": sid})
    assert r.status_code == 200
    assert r.json()["search_intent"]["primary_goal"] == PRIORITY


# --- D7: no orphan session after a failed first submission ---------------------------

def test_failed_first_submission_leaves_no_session(client, monkeypatch):
    import backend.app.main as m
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([FakeLLM("p", behavior="unavailable")]))
    before = m.sessions.count()
    r = client.post("/api/profile", json={"session_id": None, "profile": {"country": "Kenya"}})
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "analysis_unavailable"     # B7 envelope
    assert m.sessions.count() == before


def test_failed_resubmission_keeps_the_existing_session(client, monkeypatch):
    import backend.app.main as m
    sid = client.post("/api/session").json()["session_id"]
    m.sessions.get(sid).data["profile_analysis"] = {"kept": True}
    monkeypatch.setattr(m.analyzer, "chain", LLMChain([FakeLLM("p", behavior="unavailable")]))
    r = client.post("/api/profile", json={"session_id": sid, "profile": {"country": "Kenya"}})
    assert r.status_code == 503
    assert m.sessions.get(sid).data["profile_analysis"] == {"kept": True}


def test_valid_priority_helper():
    assert is_valid_priority(PRIORITY)
    assert not is_valid_priority("MSc ML")
