"""Beyond backend — FastAPI application (Phase 1 foundation).

Wires together: config -> LLM chain (Groq only for now), discovery service
(Groq browser search + user links + explicit degraded state), verification
primitive, matcher, and session-only storage. No feature endpoints yet beyond
status/foundation plumbing and one matcher demo route.
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

from pydantic import BaseModel

from .config import ConfigError, load_settings
from .analysis.profile_analyzer import AnalysisError, ProfileAnalyzer
from .discovery.base import DiscoveryService
from .discovery.groq_search import GroqSearchProvider
from .discovery.ofy import OfyFallbackProvider
from .discovery.queries import QueryGenerator
from .llm.base import QuotaExhaustedError
from .llm.groq import build_chain_from_config
from .matching.base import assess_all
from .reporting.generator import ReportGenerator
from .advisor.chat import AdvisorError, AdvisorService
from .advisor.context import build_advisor_context
from .planning.generator import ActionPlanGenerator
from .matching.ranking import rank as rank_matches
from .matching.scoring import MatchingService
from .schemas import ProfileAnalysis as _PA
from .schemas import OpportunityMatch as _OM
from .schemas import StrategicActionPlan as _AP
from .schemas import OpportunityReport
from .schemas import VerifiedOpportunity as _VO
from .schemas import (EvidenceItem, Profile, ProfileAnalysis, ProfileInput,
                      Requirement, SearchIntent)
from .sessions import SessionStore
from .verification.base import HttpFetchVerifier
from .verification.extract import EvidenceExtractor
from .verification.fetcher import SafeHttpFetcher
from .verification.pipeline import VerificationService

settings = load_settings()

app = FastAPI(title="Beyond", version="0.1.0-phase1")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins or ["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"], allow_headers=["*"])

llm_chain = build_chain_from_config(settings.llm_chain, settings.groq_api_key)
analyzer = ProfileAnalyzer(llm_chain)
discovery = DiscoveryService(
    primary=GroqSearchProvider(settings.groq_api_key,
                               token_budget=settings.discovery_token_budget)
    if settings.groq_api_key else None,
    fallback=OfyFallbackProvider())
verifier = HttpFetchVerifier()
verification_service = VerificationService(
    fetcher=SafeHttpFetcher(), extractor=EvidenceExtractor(llm_chain))
sessions = SessionStore(ttl_seconds=settings.session_ttl_seconds)


@app.on_event("startup")
def _validate() -> None:
    try:
        settings.validate()
    except ConfigError as e:
        raise RuntimeError(f"Configuration invalid: {e}") from e


class SessionOut(BaseModel):
    session_id: str
    expires_in_s: int


class ProfileIn(BaseModel):
    summary: str = ""
    evidence: list[EvidenceItem] = []
    goals: list[str] = []
    constraints: list[str] = []


class ProfileRequest(BaseModel):
    session_id: Optional[str] = None   # absent -> a new anonymous session is created
    profile: ProfileInput


# --- Phase 2A: Brain — profile analysis -------------------------------------
# Uses the LLM abstraction only (never Groq directly). Profile and analysis live
# in session memory exclusively; nothing is written to disk and nothing
# profile-related is ever logged. Output contract feeds the later Eyes ->
# Verification -> Matching pipeline (search_signals / user_evidence / constraints).

@app.post("/api/profile")
def submit_profile(req: ProfileRequest) -> dict:
    session = (sessions.get(req.session_id) if req.session_id else None) \
        or sessions.create()
    try:
        analysis = analyzer.analyze(req.profile)
    except AnalysisError as e:
        # safe diagnostics only: no secrets, no profile content
        raise HTTPException(503, {
            "error": "profile analysis unavailable",
            "detail": str(e),
            "llm_chain": llm_chain.status(),
        })
    session.data["profile"] = req.profile.model_dump(mode="json")
    session.data["profile_analysis"] = analysis.model_dump(mode="json")
    return {"session_id": session.id,
            "analysis": analysis.model_dump(mode="json")}


@app.get("/api/session/{session_id}/analysis")
def get_analysis(session_id: str) -> dict:
    session = sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "session not found (it may have expired)")
    analysis = session.data.get("profile_analysis")
    if analysis is None:
        raise HTTPException(404, "no profile analysis in this session")
    return analysis


class DiscoverRequest(BaseModel):
    session_id: str
    max_queries: Optional[int] = None    # per-run budget cap (queries)


# --- Phase 2B: Eyes — discovery ---------------------------------------------
# Profile analysis -> SearchIntent -> targeted queries -> Groq browser search
# -> raw UNVERIFIED candidates (Phase 2C verification has NOT been implemented;
# nothing here scores, verifies, or recommends). Session-only storage.

@app.post("/api/discover")
def discover(req: DiscoverRequest) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise HTTPException(404, "session not found (it may have expired)")
    analysis_data = session.data.get("profile_analysis")
    if analysis_data is None:
        raise HTTPException(400, "no profile analysis in this session — submit a profile first (POST /api/profile)")
    analysis = ProfileAnalysis.model_validate(analysis_data)

    intent = SearchIntent.from_analysis(analysis)
    generator = QueryGenerator(max_queries=req.max_queries or 4)
    queries = generator.generate(intent)
    if not queries:
        return {"status": "no_candidates",
                "search_intent": intent.model_dump(mode="json"),
                "queries": [], "candidates": [],
                "note": "profile establishes too little to form discovery queries"}

    fallback_query = " ".join(filter(None, [
        intent.target_fields[0] if intent.target_fields else None,
        intent.target_degree, "scholarship fellowship"]))
    run = discovery.discover_run(queries, fallback_query=fallback_query)
    # assign stable session-scoped ids (c1, c2, ...) for Phase 2C selection
    existing = len(session.data.get("candidates") or [])
    for i, c in enumerate(run.candidates, start=existing + 1):
        c.candidate_id = f"c{i}"
    # session-only storage of raw candidates
    session.data["candidates"] = (session.data.get("candidates") or []) +         [c.model_dump(mode="json") for c in run.candidates]
    return {
        "status": run.status.value,
        "fallback_used": run.fallback_used,
        "fallback_provider": run.fallback_provider,
        "degraded_reason": run.degraded_reason,
        "search_intent": intent.model_dump(mode="json"),
        "queries": [{"theme": q["theme"], "query": q["query"]} for q in queries],
        "query_runs": [{"theme": r.theme, "query": r.query, "status": r.status,
                        "candidates": r.candidates, "error": r.error}
                       for r in run.query_runs],
        "tokens_spent": run.tokens_spent,
        "candidates": [c.model_dump(mode="json") for c in run.candidates],
        "note": "all candidates are UNVERIFIED — funding/deadline/eligibility text "
                "is raw discovery context until Phase 2C verification",
    }


class VerifyRequest(BaseModel):
    session_id: str
    candidate_ids: Optional[list[str]] = None   # None -> verify all (bounded)
    limit: int = 3                              # conservative per-run verification cap


# --- Phase 2C: verification --------------------------------------------------
# UNVERIFIED candidates -> source resolution -> safe fetch -> grounded extraction
# -> evaluated claims -> VerifiedOpportunity. Never invents facts; conflicts and
# staleness are preserved; results are session-only. No matching/ranking here.

@app.post("/api/verify")
def verify_candidates(req: VerifyRequest) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise HTTPException(404, "session not found (it may have expired)")
    stored = session.data.get("candidates") or []
    if not stored:
        raise HTTPException(400, "no discovered candidates in this session — run POST /api/discover first")
    from .schemas import OpportunityCandidate as _OC
    if req.candidate_ids:
        selected = [_OC.model_validate(c) for c in stored
                    if c.get("candidate_id") in req.candidate_ids]
        unknown = set(req.candidate_ids) - {c.candidate_id for c in selected}
        if unknown:
            raise HTTPException(400, f"unknown candidate ids in this session: {sorted(unknown)}")
    else:
        selected = [_OC.model_validate(c) for c in stored]
    results = verification_service.verify_many(selected, limit=max(1, min(req.limit, 5)))
    session.data["verified"] = [v.model_dump(mode="json") for v in results]
    return {
        "verified": [v.model_dump(mode="json") for v in results],
        "n_verified_runs": len(results),
        "note": "verification evidence-based only; CONFLICTING/STALE/UNVERIFIED "
                "statuses are honest outcomes, not failures",
    }



@app.get("/health")
def health() -> dict:
    return {"status": "ok", "phase": "1-foundation"}


@app.post("/api/session", response_model=SessionOut)
def create_session() -> SessionOut:
    s = sessions.create()
    return SessionOut(session_id=s.id, expires_in_s=settings.session_ttl_seconds)


@app.delete("/api/session/{session_id}")
def delete_session(session_id: str) -> dict:
    if not sessions.delete(session_id):
        raise HTTPException(404, "session not found (it may have expired)")
    return {"deleted": True}


@app.get("/api/status")
def status() -> dict:
    """Safe runtime status: chain configuration, no secrets."""
    return {
        "llm_chain": llm_chain.status(),
        "discovery": {
            "primary": discovery.primary.name if discovery.primary else None,
            "available": discovery.primary.available() if discovery.primary else False,
            "tokens_spent_today": (discovery.primary.tokens_spent
                                   if discovery.primary else 0),
            "token_budget": settings.discovery_token_budget,
        },
        "active_sessions": sessions.count(),
        "verification": {"provider": verifier.name},
    }


class MatchRequest(BaseModel):
    # legacy Phase-1 demo shape (requirements + profile) OR Phase 2D session shape
    requirements: Optional[list[Requirement]] = None
    profile: Optional[ProfileIn] = None
    session_id: Optional[str] = None
    opportunity_ids: Optional[list[str]] = None


matching_service = MatchingService()
report_generator = ReportGenerator()
action_plan_generator = ActionPlanGenerator()
advisor_service = AdvisorService(llm_chain)


@app.post("/api/match")
def match(req: MatchRequest) -> dict:
    """Deterministic matching. Two shapes (backwards compatible):
    - legacy Phase-1 demo: {requirements, profile}
    - Phase 2D session flow: {session_id, opportunity_ids?} — matches the
      session's verified opportunities against the session's Phase 2A analysis,
      ranks deterministically, preserves all uncertainty. Session-only."""
    if req.session_id is not None:
        return _match_session(req)
    if req.requirements is None or req.profile is None:
        raise HTTPException(400, "provide either {session_id[, opportunity_ids]} "
                                 "or the legacy {requirements, profile} shape")
    assessments = assess_all(req.requirements, req.profile.evidence)
    return {"assessments": [a.model_dump(mode="json") for a in assessments]}


def _match_session(req: MatchRequest) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise HTTPException(404, "session not found (it may have expired)")
    analysis_data = session.data.get("profile_analysis")
    if analysis_data is None:
        raise HTTPException(400, "no profile analysis in this session — submit a "
                                 "profile first (POST /api/profile)")
    verified_data = session.data.get("verified") or []
    if not verified_data:
        raise HTTPException(400, "no verified opportunities in this session — run "
                                 "POST /api/verify first")
    analysis = _PA.model_validate(analysis_data)
    verified = [_VO.model_validate(v) for v in verified_data]
    if req.opportunity_ids:
        verified = [v for v in verified
                    if (v.candidate_id or v.candidate.candidate_id) in req.opportunity_ids]
        unknown = set(req.opportunity_ids) - {
            v.candidate_id or v.candidate.candidate_id for v in verified}
        if unknown:
            raise HTTPException(400, f"unknown opportunity ids in this session: {sorted(unknown)}")
    matches = [matching_service.match_one(analysis, v) for v in verified]
    ranked = rank_matches(matches, analysis)
    session.data["matches"] = [m.model_dump(mode="json") for m in ranked]
    return {
        "ranking": [
            {"rank": i + 1,
             "candidate_id": m.candidate_id,
             "opportunity": m.opportunity_name,
             "eligibility_status": m.eligibility_status.value,
             "compatibility_score": m.compatibility_score,
             "confidence_score": m.confidence_score,
             "funding_fit": m.funding_fit.value,
             "actionability_status": m.actionability_status.value}
            for i, m in enumerate(ranked)],
        "matches": [m.model_dump(mode="json") for m in ranked],
        "note": "evidence-based fit estimates — NOT guaranteed eligibility; "
                "unknown/conflicting/stale information is preserved, never resolved",
    }


# NOTE: no LLM-calling endpoint is exposed yet — the chain is wired and tested
# with mocks; the first real LLM endpoint arrives with the Phase 2 vertical slice.


class ReportRequest(BaseModel):
    session_id: str
    opportunity_ids: Optional[list[str]] = None   # None -> all ranked matches


# --- Phase 2E: Opportunity Report --------------------------------------------
# Pure reporting: consumes the session's 2A analysis, 2C verified opportunities
# and 2D ranked matches. Deterministic; no LLM, no discovery, no verification,
# no re-ranking. Scores/statuses/evidence are copied, never recomputed or
# invented. Session-only storage.

@app.post("/api/report")
def generate_report(req: ReportRequest) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise HTTPException(404, "session not found (it may have expired)")
    for key, hint in (("profile_analysis", "POST /api/profile"),
                      ("verified", "POST /api/verify"),
                      ("matches", "POST /api/match")):
        if not session.data.get(key):
            raise HTTPException(400, f"no {key.replace('_', ' ')} in this session — "
                                     f"run {hint} first")
    analysis = _PA.model_validate(session.data["profile_analysis"])
    verified = [_VO.model_validate(v) for v in session.data["verified"]]
    matches = [_OM.model_validate(m) for m in session.data["matches"]]
    if req.opportunity_ids is not None:
        if not req.opportunity_ids:
            raise HTTPException(400, "opportunity_ids must be non-empty when provided")
        matches = [m for m in matches if m.candidate_id in req.opportunity_ids]
        unknown = set(req.opportunity_ids) - {m.candidate_id for m in matches}
        if unknown:
            raise HTTPException(400, f"unknown opportunity ids in this session: "
                                     f"{sorted(unknown)}")
    report = report_generator.generate(analysis, matches, verified)
    session.data["report"] = report.model_dump(mode="json")
    return report.model_dump(mode="json")


class ActionPlanRequest(BaseModel):
    session_id: str
    opportunity_ids: Optional[list[str]] = None   # None -> the ranked 2D set


# --- Phase 2F: Strategic Action Plan -----------------------------------------
# Deterministic planning over the session's 2A analysis + 2E report (which itself
# carries the 2C/2D evidence). No LLM, no discovery, no verification, no
# re-ranking, no invented facts; advice is never presented as an official
# requirement. Session-only storage.

@app.post("/api/action-plan")
def generate_action_plan(req: ActionPlanRequest) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise HTTPException(404, "session not found (it may have expired)")
    for key, hint in (("profile_analysis", "POST /api/profile"),
                      ("verified", "POST /api/verify"),
                      ("matches", "POST /api/match"),
                      ("report", "POST /api/report")):
        if not session.data.get(key):
            phase = {"report": "Phase 2E report", "matches": "Phase 2D matches",
                     "verified": "Phase 2C verified opportunities",
                     "profile_analysis": "Phase 2A profile analysis"}[key]
            raise HTTPException(400, f"{phase} is required. Run {hint} first.")
    analysis = _PA.model_validate(session.data["profile_analysis"])
    report = OpportunityReport.model_validate(session.data["report"])
    if req.opportunity_ids is not None:
        if not req.opportunity_ids:
            raise HTTPException(400, "opportunity_ids must be non-empty when provided")
        known = {e.candidate_id for e in report.entries}
        unknown = set(req.opportunity_ids) - known
        if unknown:
            raise HTTPException(400, f"unknown opportunity ids in this session: "
                                     f"{sorted(unknown)}")
        report.entries = [e for e in report.entries
                          if e.candidate_id in req.opportunity_ids]
        for i, e in enumerate(report.entries, start=1):
            e.rank = i                       # keep relative order, renumber
    plan = action_plan_generator.generate(analysis, report)
    session.data["action_plan"] = plan.model_dump(mode="json")
    return plan.model_dump(mode="json")


class AdvisorChatRequest(BaseModel):
    session_id: str
    message: str
    opportunity_id: Optional[str] = None


# --- Phase 2G: Strategic Advisor Chat ----------------------------------------
# Decision-support over the session's 2A-2F context via the existing LLM chain.
# No discovery, no verification, no scoring, no mutation of any stored output.
# Conversation history is bounded and session-only. Advice is never presented
# as verified fact; the advisor is a strategic advisor, not a web researcher.

@app.post("/api/advisor/chat")
def advisor_chat(req: AdvisorChatRequest) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise HTTPException(404, "session not found (it may have expired)")
    for key, hint in (("profile_analysis", "POST /api/profile"),
                      ("verified", "POST /api/verify"),
                      ("matches", "POST /api/match"),
                      ("report", "POST /api/report"),
                      ("action_plan", "POST /api/action-plan")):
        if not session.data.get(key):
            phase = {"profile_analysis": "Phase 2A profile analysis",
                     "verified": "Phase 2C verified opportunities",
                     "matches": "Phase 2D matches",
                     "report": "Phase 2E report",
                     "action_plan": "Phase 2F action plan"}[key]
            raise HTTPException(400, f"{phase} is required. Run {hint} first.")
    if not req.message.strip():
        raise HTTPException(400, "message must be non-empty")
    if len(req.message) > 2000:
        raise HTTPException(400, "message exceeds 2000 characters")
    valid_ids = {e.get("candidate_id") for e in session.data["report"].get("entries", [])
                 if e.get("candidate_id")}
    if req.opportunity_id is not None and req.opportunity_id not in valid_ids:
        raise HTTPException(400, f"opportunity_id '{req.opportunity_id}' is not in "
                                 "this session's report")
    context = build_advisor_context(
        _PA.model_validate(session.data["profile_analysis"]),
        [_VO.model_validate(v) for v in session.data["verified"]],
        [_OM.model_validate(m) for m in session.data["matches"]],
        OpportunityReport.model_validate(session.data["report"]),
        _AP.model_validate(session.data["action_plan"]),
        focus_opportunity_id=req.opportunity_id)
    try:
        response = advisor_service.chat(session, req.message, context,
                                        valid_ids, req.opportunity_id)
    except AdvisorError as e:
        raise HTTPException(503, {"error": "advisor unavailable",
                                  "detail": str(e)[:300]})
    return response.model_dump(mode="json")
