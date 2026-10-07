"""Beyond backend — FastAPI application (Phase 1 foundation).

Wires together: config -> LLM chain (Groq only for now), discovery service
(Groq browser search + user links + explicit degraded state), verification
primitive, matcher, and session-only storage. No feature endpoints yet beyond
status/foundation plumbing and one matcher demo route.
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import ConfigError, load_settings
from .analysis.profile_analyzer import AnalysisError, ProfileAnalyzer
from .discovery.base import DiscoveryService
from .discovery.groq_search import GroqSearchProvider
from .llm.base import QuotaExhaustedError
from .llm.groq import build_chain_from_config
from .matching.base import assess_all
from .schemas import EvidenceItem, Profile, Requirement
from .sessions import SessionStore
from .verification.base import HttpFetchVerifier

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
    if settings.groq_api_key else None)
verifier = HttpFetchVerifier()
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


class AnalyzeProfileRequest(BaseModel):
    session_id: str
    profile_text: str


# --- Phase 2A: Brain — profile analysis -------------------------------------
# The output contract (evidence/goals/constraints/gaps/uncertainties/search
# signals) is designed as the input for the later Eyes -> Verification ->
# Matching pipeline; none of those layers are invoked here.

@app.post("/api/profile/analyze")
def analyze_profile(req: AnalyzeProfileRequest) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise HTTPException(404, "session not found (it may have expired)")
    try:
        analysis = analyzer.analyze(req.profile_text)
    except AnalysisError as e:
        raise HTTPException(503, f"profile analysis unavailable: {e}")
    # session-only storage; analysis dies with the session
    session.data["profile"] = analysis.model_dump(mode="json")
    return analysis.model_dump(mode="json")


@app.get("/api/session/{session_id}/analysis")
def get_analysis(session_id: str) -> dict:
    session = sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "session not found (it may have expired)")
    analysis = session.data.get("profile")
    if analysis is None:
        raise HTTPException(404, "no profile analysis in this session")
    return analysis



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
    requirements: list[Requirement]
    profile: ProfileIn


@app.post("/api/match")
def match(req: MatchRequest) -> dict:
    """Deterministic requirement/evidence matching (foundation demo of the
    future matching engine). Session profile may also be used once wired."""
    assessments = assess_all(req.requirements, req.profile.evidence)
    return {"assessments": [a.model_dump(mode="json") for a in assessments]}


# NOTE: no LLM-calling endpoint is exposed yet — the chain is wired and tested
# with mocks; the first real LLM endpoint arrives with the Phase 2 vertical slice.
