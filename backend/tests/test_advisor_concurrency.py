"""Milestone M2 Workstream B Part 1 — Advisor Concurrency & Context Isolation.

Deterministic thread-interleaving regression tests verifying that concurrent
AdvisorService.chat() and FastAPI /api/advisor/chat requests never share or
overwrite per-request context on AdvisorService (`self._current_context`),
never leak recommended targets/URLs/fallbacks across sessions, and isolate
conversation histories even under simultaneous multi-session load.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import threading
from typing import Callable

from fastapi.testclient import TestClient

from backend.app import limits
from backend.app.advisor.chat import (
    NO_RECOMMENDATION_ANSWER,
    AdvisorService,
)
from backend.app.advisor.context import build_advisor_context, recommendation_buckets
from backend.app.llm.base import LLMChain, LLMProvider, LLMResponse
import backend.app.main as main_mod
from backend.app.matching.scoring import MatchingService
from backend.app.planning.generator import ActionPlanGenerator
from backend.app.reporting.generator import ReportGenerator
from backend.app.schemas import (
    Claim,
    ClaimCategory,
    ClaimStatus,
    EvidenceItem,
    OpportunityCandidate,
    ProfileAnalysis,
    ProfileGap,
    SourceClassification,
    VerifiedOpportunity,
)


_TIMEOUT_S = 5.0


class _SessionStub:
    def __init__(self):
        self.data: dict = {}


class InterleavingLLM(LLMProvider):
    """Deterministic LLMProvider stub that executes caller-supplied callbacks
    to enforce exact thread interleaving inside complete()."""

    def __init__(
        self,
        handler: Callable[[str], str],
        name: str = "interleaving-fake",
    ):
        self._name = name
        self._handler = handler

    @property
    def name(self) -> str:  # type: ignore[override]
        return self._name

    def available(self) -> bool:
        return True

    def complete(
        self,
        messages: list[dict],
        *,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        json_mode: bool = False,
    ) -> LLMResponse:
        user_prompt = messages[-1]["content"]
        content = self._handler(user_prompt)
        return LLMResponse(
            content=content,
            provider=self._name,
            model="fake-interleave",
            json_mode=json_mode,
        )


def _claim(category: ClaimCategory, value: str, url: str) -> Claim:
    return Claim(
        field=category.value,
        value=value,
        status=ClaimStatus.VERIFIED,
        quote=value,
        category=category,
        evidence_ids=["ev0"],
        source_url=url,
    )


def _build_profile() -> ProfileAnalysis:
    return ProfileAnalysis(
        goals=["Fully funded Master's in ML/AI"],
        user_evidence=[
            EvidenceItem(kind="graduation_date", value="July/August 2027"),
            EvidenceItem(kind="other", value="Computer Science student, University of Nairobi"),
            EvidenceItem(kind="experience", value="6-month fintech internship"),
            EvidenceItem(kind="language", value="English fluent"),
        ],
        search_signals={
            "current_field": "Computer Science",
            "target_field": "ML/AI",
            "target_degree": "Master's",
            "funding_requirement": "Fully funded",
            "expected_graduation": "July 2027",
            "geography": "Kenya",
            "level_of_study_detail": "final year BSc",
        },
        constraints=[
            {
                "kind": "funding_requirement",
                "value": "Fully funded",
                "explicitly_stated": True,
            }
        ],
        profile_gaps=[
            ProfileGap(area="research/publications", why_it_matters="x", severity="high")
        ],
    )


def _build_opportunity(
    *,
    name: str,
    url: str,
    cid: str = "c1",
    recommended: bool = True,
) -> VerifiedOpportunity:
    if recommended:
        claims = [
            _claim(ClaimCategory.DEGREE_LEVEL, "Master's programme", url),
            _claim(ClaimCategory.FIELD, "Machine Learning", url),
            _claim(ClaimCategory.FUNDING, "fully funded covering tuition and living", url),
            _claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "students from across Africa", url),
            _claim(ClaimCategory.DEADLINE, "15 January 2030", url),
        ]
    else:
        claims = [
            _claim(ClaimCategory.DEGREE_LEVEL, "PhD programme", url),
            _claim(ClaimCategory.FIELD, "Ancient History", url),
            _claim(ClaimCategory.CITIZENSHIP_ELIGIBILITY, "US citizens only", url),
            _claim(ClaimCategory.DEADLINE, "15 January 2030", url),
        ]
    return VerifiedOpportunity(
        candidate=OpportunityCandidate(
            name=name,
            url=url,
            source="live_search",
            candidate_id=cid,
        ),
        source_classification=SourceClassification.OFFICIAL_PROGRAM,
        claims=claims,
        verified_at=None,
        overall_status="verified",
    )


def _build_session_artifacts(
    *,
    name: str,
    url: str,
    cid: str = "c1",
    recommended: bool = True,
):
    profile = _build_profile()
    opp = _build_opportunity(name=name, url=url, cid=cid, recommended=recommended)
    matches = [MatchingService().match_one(profile, opp)]
    report = ReportGenerator().generate(profile, matches, [opp])
    plan = ActionPlanGenerator().generate(profile, report)
    buckets = recommendation_buckets(report, matches)
    rec_ids = set(buckets["recommended_application_target_ids"])
    if recommended:
        assert cid in rec_ids, f"expected {cid} to be recommended, got {buckets}"
    else:
        assert rec_ids == set(), f"expected no recommended targets, got {buckets}"
    context = build_advisor_context(profile, [opp], matches, report, plan)
    return profile, [opp], matches, report, plan, context, rec_ids


def _seed_api_session(
    client: TestClient,
    *,
    name: str,
    url: str,
    cid: str = "c1",
    recommended: bool = True,
) -> str:
    sid = client.post("/api/session").json()["session_id"]
    session = main_mod.sessions.get(sid)
    assert session is not None
    profile, opps, matches, report, plan, _, _ = _build_session_artifacts(
        name=name, url=url, cid=cid, recommended=recommended
    )
    session.data["profile_analysis"] = profile.model_dump(mode="json")
    session.data["verified"] = [o.model_dump(mode="json") for o in opps]
    session.data["matches"] = [m.model_dump(mode="json") for m in matches]
    session.data["report"] = report.model_dump(mode="json")
    session.data["action_plan"] = plan.model_dump(mode="json")
    return sid


def _wrap_parse_signal(
    service: AdvisorService,
    monkeypatch,
    marker: str,
    parsed_event: threading.Event,
) -> None:
    """Signal `parsed_event` once `_parse()` finishes for the context holding `marker`."""
    orig_parse = service._parse

    def wrapped_parse(*args, **kwargs):
        ctx = kwargs.get("context") or ""
        try:
            return orig_parse(*args, **kwargs)
        finally:
            if marker in ctx:
                parsed_event.set()

    monkeypatch.setattr(service, "_parse", wrapped_parse)


def _json_answer(answer: str, refs: list[str]) -> str:
    return json.dumps({"answer": answer, "referenced_opportunity_ids": refs})


# ---------------------------------------------------------------------------
# 1. Two sessions sharing "c1" with distinct recommended targets & URLs
# ---------------------------------------------------------------------------

def test_direct_service_interleaved_sessions_preserve_own_context_and_url(monkeypatch):
    _, _, _, _, _, ctx_a, rec_a = _build_session_artifacts(
        name="Alpha Recommended Scholarship",
        url="https://alpha.example.org/apply",
        recommended=True,
    )
    _, _, _, _, _, ctx_b, rec_b = _build_session_artifacts(
        name="Beta Secret Fellowship",
        url="https://beta.example.org/apply",
        recommended=True,
    )

    a_entered = threading.Event()
    b_entered = threading.Event()
    a_parsed = threading.Event()

    def handle(prompt: str) -> str:
        if "Alpha Recommended Scholarship" in prompt:
            a_entered.set()
            assert b_entered.wait(timeout=_TIMEOUT_S), "Session B did not enter complete()"
            return _json_answer(
                "Apply to Alpha Recommended Scholarship (c1) at https://alpha.example.org/apply.",
                ["c1"],
            )
        if "Beta Secret Fellowship" in prompt:
            assert a_entered.wait(timeout=_TIMEOUT_S), "Session A did not enter complete()"
            b_entered.set()
            assert a_parsed.wait(timeout=_TIMEOUT_S), "Session A did not complete _parse()"
            return _json_answer(
                "Apply to Beta Secret Fellowship (c1) at https://beta.example.org/apply.",
                ["c1"],
            )
        raise AssertionError("unexpected prompt")

    svc = AdvisorService(LLMChain([InterleavingLLM(handle)]))
    _wrap_parse_signal(svc, monkeypatch, "Alpha Recommended Scholarship", a_parsed)

    sess_a, sess_b = _SessionStub(), _SessionStub()
    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_a = pool.submit(
            svc.chat, sess_a, "Should I apply to Alpha?", ctx_a, {"c1"}, None, rec_a
        )
        fut_b = pool.submit(
            svc.chat, sess_b, "Should I apply to Beta?", ctx_b, {"c1"}, None, rec_b
        )
        resp_a = fut_a.result(timeout=_TIMEOUT_S)
        resp_b = fut_b.result(timeout=_TIMEOUT_S)

    assert "Alpha Recommended Scholarship" in resp_a.answer
    assert "https://alpha.example.org/apply" in resp_a.answer
    assert "Beta Secret Fellowship" not in resp_a.answer
    assert "https://beta.example.org/apply" not in resp_a.answer

    assert "Beta Secret Fellowship" in resp_b.answer
    assert "https://beta.example.org/apply" in resp_b.answer
    assert "Alpha Recommended Scholarship" not in resp_b.answer
    assert "https://alpha.example.org/apply" not in resp_b.answer

    assert not hasattr(svc, "_current_context")


def test_api_interleaved_sessions_preserve_own_context_and_url(client, monkeypatch):
    sid_a = _seed_api_session(
        client,
        name="Alpha Recommended Scholarship",
        url="https://alpha.example.org/apply",
        recommended=True,
    )
    sid_b = _seed_api_session(
        client,
        name="Beta Secret Fellowship",
        url="https://beta.example.org/apply",
        recommended=True,
    )

    a_entered = threading.Event()
    b_entered = threading.Event()
    a_parsed = threading.Event()

    def handle(prompt: str) -> str:
        if "Alpha Recommended Scholarship" in prompt:
            a_entered.set()
            assert b_entered.wait(timeout=_TIMEOUT_S)
            return _json_answer(
                "Apply to Alpha Recommended Scholarship (c1) at https://alpha.example.org/apply.",
                ["c1"],
            )
        if "Beta Secret Fellowship" in prompt:
            assert a_entered.wait(timeout=_TIMEOUT_S)
            b_entered.set()
            assert a_parsed.wait(timeout=_TIMEOUT_S)
            return _json_answer(
                "Apply to Beta Secret Fellowship (c1) at https://beta.example.org/apply.",
                ["c1"],
            )
        raise AssertionError("unexpected prompt")

    monkeypatch.setattr(main_mod.advisor_service, "chain", LLMChain([InterleavingLLM(handle)]))
    _wrap_parse_signal(
        main_mod.advisor_service, monkeypatch, "Alpha Recommended Scholarship", a_parsed
    )

    def post_chat(sid: str, msg: str):
        c = TestClient(main_mod.app)
        return c.post("/api/advisor/chat", json={"session_id": sid, "message": msg})

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_a = pool.submit(post_chat, sid_a, "Advice for Alpha?")
        fut_b = pool.submit(post_chat, sid_b, "Advice for Beta?")
        res_a = fut_a.result(timeout=_TIMEOUT_S)
        res_b = fut_b.result(timeout=_TIMEOUT_S)

    assert res_a.status_code == 200
    assert res_b.status_code == 200
    body_a = res_a.json()
    body_b = res_b.json()

    assert "Alpha Recommended Scholarship" in body_a["answer"]
    assert "https://alpha.example.org/apply" in body_a["answer"]
    assert "Beta Secret Fellowship" not in body_a["answer"]

    assert "Beta Secret Fellowship" in body_b["answer"]
    assert "https://beta.example.org/apply" in body_b["answer"]
    assert "Alpha Recommended Scholarship" not in body_b["answer"]

    assert not hasattr(main_mod.advisor_service, "_current_context")


# ---------------------------------------------------------------------------
# 2. Concurrent fallback isolation + history isolation
# ---------------------------------------------------------------------------

def test_api_concurrent_fallback_and_history_isolation(client, monkeypatch):
    sid_a = _seed_api_session(
        client,
        name="Alpha Recommended Scholarship",
        url="https://alpha.example.org/apply",
        recommended=True,
    )
    sid_b = _seed_api_session(
        client,
        name="Beta Secret Fellowship",
        url="https://beta.example.org/apply",
        recommended=True,
    )

    a_entered = threading.Event()
    b_entered = threading.Event()
    a_parsed = threading.Event()

    def handle(prompt: str) -> str:
        if "Alpha Recommended Scholarship" in prompt:
            a_entered.set()
            assert b_entered.wait(timeout=_TIMEOUT_S)
            # Triggers deterministic guard (unknown opportunity)
            return _json_answer("Apply to Invented External Fellowship.", [])
        if "Beta Secret Fellowship" in prompt:
            assert a_entered.wait(timeout=_TIMEOUT_S)
            b_entered.set()
            assert a_parsed.wait(timeout=_TIMEOUT_S)
            return _json_answer(
                "Apply to Beta Secret Fellowship (c1) at https://beta.example.org/apply.",
                ["c1"],
            )
        raise AssertionError("unexpected prompt")

    monkeypatch.setattr(main_mod.advisor_service, "chain", LLMChain([InterleavingLLM(handle)]))
    _wrap_parse_signal(
        main_mod.advisor_service, monkeypatch, "Alpha Recommended Scholarship", a_parsed
    )

    def post_chat(sid: str, msg: str):
        c = TestClient(main_mod.app)
        return c.post("/api/advisor/chat", json={"session_id": sid, "message": msg})

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_a = pool.submit(post_chat, sid_a, "Question from Session A")
        fut_b = pool.submit(post_chat, sid_b, "Question from Session B")
        res_a = fut_a.result(timeout=_TIMEOUT_S)
        res_b = fut_b.result(timeout=_TIMEOUT_S)

    assert res_a.status_code == 200
    assert res_b.status_code == 200
    ans_a = res_a.json()["answer"]
    ans_b = res_b.json()["answer"]

    assert ans_a.startswith("I can't answer that safely")
    assert "Alpha Recommended Scholarship" in ans_a
    assert "Beta Secret Fellowship" not in ans_a
    assert "Invented External Fellowship" not in ans_a

    assert "Beta Secret Fellowship" in ans_b
    assert "https://beta.example.org/apply" in ans_b
    assert "Alpha Recommended Scholarship" not in ans_b

    hist_a_res = client.get(f"/api/session/{sid_a}/advisor/history")
    hist_b_res = client.get(f"/api/session/{sid_b}/advisor/history")
    assert hist_a_res.status_code == 200
    assert hist_b_res.status_code == 200

    hist_a = hist_a_res.json()["messages"]
    hist_b = hist_b_res.json()["messages"]
    assert hist_a == [
        {"role": "user", "content": "Question from Session A"},
        {"role": "assistant", "content": ans_a},
    ]
    assert hist_b == [
        {"role": "user", "content": "Question from Session B"},
        {"role": "assistant", "content": ans_b},
    ]
    assert not hasattr(main_mod.advisor_service, "_current_context")


# ---------------------------------------------------------------------------
# 3. Reverse case: Session A recommended Alpha, Session B weak-only (set())
# ---------------------------------------------------------------------------

def test_direct_and_api_reverse_weak_only_does_not_leak_alpha(client, monkeypatch):
    # Direct AdvisorService.chat() check
    _, _, _, _, _, ctx_a, rec_a = _build_session_artifacts(
        name="Alpha Recommended Scholarship",
        url="https://alpha.example.org/apply",
        recommended=True,
    )
    _, _, _, _, _, ctx_b, rec_b = _build_session_artifacts(
        name="Weak History Fellowship",
        url="https://weak.example.org/apply",
        recommended=False,
    )
    assert rec_b == set()

    a_entered = threading.Event()
    b_entered = threading.Event()
    b_parsed = threading.Event()

    def handle_direct(prompt: str) -> str:
        if "Alpha Recommended Scholarship" in prompt:
            assert b_entered.wait(timeout=_TIMEOUT_S)
            a_entered.set()
            assert b_parsed.wait(timeout=_TIMEOUT_S)
            return _json_answer(
                "Apply to Alpha Recommended Scholarship (c1) at https://alpha.example.org/apply.",
                ["c1"],
            )
        if "Weak History Fellowship" in prompt:
            b_entered.set()
            assert a_entered.wait(timeout=_TIMEOUT_S)
            return _json_answer("Apply to Invented External Fellowship.", [])
        raise AssertionError("unexpected prompt")

    svc = AdvisorService(LLMChain([InterleavingLLM(handle_direct)]))
    _wrap_parse_signal(svc, monkeypatch, "Weak History Fellowship", b_parsed)

    with ThreadPoolExecutor(max_workers=2) as pool:
        fa = pool.submit(svc.chat, _SessionStub(), "qA", ctx_a, {"c1"}, None, rec_a)
        fb = pool.submit(svc.chat, _SessionStub(), "qB", ctx_b, {"c1"}, None, rec_b)
        ra = fa.result(timeout=_TIMEOUT_S)
        rb = fb.result(timeout=_TIMEOUT_S)

    assert "Alpha Recommended Scholarship" in ra.answer
    assert "https://alpha.example.org/apply" in ra.answer
    assert rb.answer == NO_RECOMMENDATION_ANSWER
    assert "Alpha Recommended Scholarship" not in rb.answer
    assert not hasattr(svc, "_current_context")

    # API / TestClient check
    sid_a = _seed_api_session(
        client,
        name="Alpha Recommended Scholarship",
        url="https://alpha.example.org/apply",
        recommended=True,
    )
    sid_b = _seed_api_session(
        client,
        name="Weak History Fellowship",
        url="https://weak.example.org/apply",
        recommended=False,
    )

    a_entered_api = threading.Event()
    b_entered_api = threading.Event()
    b_parsed_api = threading.Event()

    def handle_api(prompt: str) -> str:
        if "Alpha Recommended Scholarship" in prompt:
            assert b_entered_api.wait(timeout=_TIMEOUT_S)
            a_entered_api.set()
            assert b_parsed_api.wait(timeout=_TIMEOUT_S)
            return _json_answer(
                "Apply to Alpha Recommended Scholarship (c1) at https://alpha.example.org/apply.",
                ["c1"],
            )
        if "Weak History Fellowship" in prompt:
            b_entered_api.set()
            assert a_entered_api.wait(timeout=_TIMEOUT_S)
            return _json_answer(
                "Apply to Weak History Fellowship now, it is your best option.",
                ["c1"],
            )
        raise AssertionError("unexpected prompt")

    monkeypatch.setattr(main_mod.advisor_service, "chain", LLMChain([InterleavingLLM(handle_api)]))
    _wrap_parse_signal(
        main_mod.advisor_service, monkeypatch, "Weak History Fellowship", b_parsed_api
    )

    def post_chat(sid: str, msg: str):
        c = TestClient(main_mod.app)
        return c.post("/api/advisor/chat", json={"session_id": sid, "message": msg})

    with ThreadPoolExecutor(max_workers=2) as pool:
        fa_api = pool.submit(post_chat, sid_a, "Reverse A")
        fb_api = pool.submit(post_chat, sid_b, "Reverse B")
        res_a = fa_api.result(timeout=_TIMEOUT_S)
        res_b = fb_api.result(timeout=_TIMEOUT_S)

    assert res_a.status_code == 200
    assert res_b.status_code == 200
    assert "Alpha Recommended Scholarship" in res_a.json()["answer"]
    assert res_b.json()["answer"] == NO_RECOMMENDATION_ANSWER
    assert "Alpha Recommended Scholarship" not in res_b.json()["answer"]
    assert not hasattr(main_mod.advisor_service, "_current_context")


# ---------------------------------------------------------------------------
# 4. Stress test: 3-session concurrent interleaving across 5 rounds
# ---------------------------------------------------------------------------

def test_three_session_stress_interleaving_five_rounds(client, monkeypatch):
    assert limits.SLOT_CAPACITY["llm"] == 3

    sessions_cfg = [
        ("Alpha Zero Scholarship", "https://alpha0.example.org/apply", True),
        ("Beta One Fellowship", "https://beta1.example.org/apply", True),
        ("Gamma Two Grant", "https://gamma2.example.org/apply", False),
    ]
    sids = [
        _seed_api_session(client, name=name, url=url, recommended=rec)
        for name, url, rec in sessions_cfg
    ]

    rounds = 5
    barrier_lock = threading.Lock()
    active_barrier = threading.Barrier(3)
    in_flight = 0
    max_in_flight = 0

    def handle(prompt: str) -> str:
        nonlocal in_flight, max_in_flight
        with barrier_lock:
            in_flight += 1
            if in_flight > max_in_flight:
                max_in_flight = in_flight
            barrier = active_barrier
        try:
            barrier.wait(timeout=_TIMEOUT_S)
        finally:
            with barrier_lock:
                in_flight -= 1

        if "Alpha Zero Scholarship" in prompt:
            return _json_answer(
                "Apply to Alpha Zero Scholarship (c1) at https://alpha0.example.org/apply.",
                ["c1"],
            )
        if "Beta One Fellowship" in prompt:
            return _json_answer("Apply to Invented External Fellowship.", [])
        if "Gamma Two Grant" in prompt:
            return _json_answer("Apply to Invented External Fellowship.", [])
        raise AssertionError("unexpected prompt")

    monkeypatch.setattr(main_mod.advisor_service, "chain", LLMChain([InterleavingLLM(handle)]))

    def post_chat(sid: str, msg: str):
        c = TestClient(main_mod.app)
        return c.post("/api/advisor/chat", json={"session_id": sid, "message": msg})

    for round_idx in range(rounds):
        active_barrier = threading.Barrier(3)
        with ThreadPoolExecutor(max_workers=3) as pool:
            f0 = pool.submit(post_chat, sids[0], f"round-{round_idx}-alpha")
            f1 = pool.submit(post_chat, sids[1], f"round-{round_idx}-beta")
            f2 = pool.submit(post_chat, sids[2], f"round-{round_idx}-gamma")
            r0 = f0.result(timeout=_TIMEOUT_S)
            r1 = f1.result(timeout=_TIMEOUT_S)
            r2 = f2.result(timeout=_TIMEOUT_S)

        assert r0.status_code == 200
        assert r1.status_code == 200
        assert r2.status_code == 200

        a0 = r0.json()["answer"]
        a1 = r1.json()["answer"]
        a2 = r2.json()["answer"]

        assert "Alpha Zero Scholarship" in a0
        assert "https://alpha0.example.org/apply" in a0
        assert "Beta One Fellowship" not in a0 and "Gamma Two Grant" not in a0

        assert a1.startswith("I can't answer that safely")
        assert "Beta One Fellowship" in a1
        assert "Alpha Zero Scholarship" not in a1 and "Gamma Two Grant" not in a1

        assert a2 == NO_RECOMMENDATION_ANSWER
        assert "Alpha Zero Scholarship" not in a2 and "Beta One Fellowship" not in a2

    assert max_in_flight == 3
    assert not hasattr(main_mod.advisor_service, "_current_context")

    expected_markers = [
        ("alpha", "Alpha Zero Scholarship"),
        ("beta", "Beta One Fellowship"),
        ("gamma", NO_RECOMMENDATION_ANSWER),
    ]
    for sid, (q_tag, a_marker) in zip(sids, expected_markers):
        hist_res = client.get(f"/api/session/{sid}/advisor/history")
        assert hist_res.status_code == 200
        msgs = hist_res.json()["messages"]
        assert len(msgs) == rounds * 2
        for idx in range(rounds):
            assert msgs[2 * idx] == {"role": "user", "content": f"round-{idx}-{q_tag}"}
            assert msgs[2 * idx + 1]["role"] == "assistant"
            assert a_marker in msgs[2 * idx + 1]["content"]
