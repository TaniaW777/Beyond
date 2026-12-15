"""Beyond backend — FastAPI application (Phases 1–2G single-worker API).

Wires together: config -> Groq LLM chain, Strategic Profile Analysis (2A),
Opportunity Discovery (2B: Groq browser search + OFY curated fallback + user
links + explicit degraded state), Official-Source Verification (2C),
Deterministic Matching & Ranking (2D), Opportunity Report (2E), Strategic
Action Plan (2F), Grounded Strategic Advisor Chat (2G), session-only
in-memory storage + reload recovery (R1/B8), SSRF-safe fetching (S1), and
always-on rolling-window rate limits, slots, and shared search budget (S2).
"""
from __future__ import annotations

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import copy
from types import SimpleNamespace
from typing import Optional

from pydantic import BaseModel, Field

from . import errors as api_errors
from . import limits
from .config import ConfigError, load_settings
from .analysis.objectives import validate_objectives
from .analysis.profile_analyzer import AnalysisError, ProfileAnalyzer
from .discovery.base import DiscoveryRunResult, DiscoveryService
from .discovery.groq_search import GroqSearchProvider
from .discovery.ofy import OfyFallbackProvider
from .discovery.queries import QueryGenerator
from .discovery.selection import select_for_verification
from .llm.base import QuotaExhaustedError
from .llm.groq import build_chain_from_config
from .matching.base import assess_all
from .reporting.generator import ReportGenerator
from .advisor.chat import AdvisorError, AdvisorService
from .advisor.context import (build_advisor_context,
                             recommendation_buckets)
from .planning.generator import ActionPlanGenerator
from .matching.ranking import rank as rank_matches
from .matching.scoring import MatchingService
from .schemas import ProfileAnalysis as _PA
from .schemas import OpportunityMatch as _OM
from .schemas import StrategicActionPlan as _AP
from .schemas import OpportunityReport
from .schemas import VerifiedOpportunity as _VO
from .schemas import (DiscoveryStatus, EvidenceItem, Profile, ProfileAnalysis,
                      ProfileInput, Requirement, SearchIntent, utcnow)
from .sessions import LAST_GOOD_KEY, RESULT_KEYS, SessionStore
from .verification.base import HttpFetchVerifier
from .verification.extract import EvidenceExtractor
from .verification.fetcher import SafeHttpFetcher
from .verification.pipeline import VerificationService

def _apply_startup_budgets(cfg) -> None:
    """Configure process-lifetime S2/Groq budgets once at startup before serving."""
    limits.configure_search_budget(cfg.discovery_token_budget)
    limits.configure_groq_call_budget(
        cfg.groq_call_budget
        if isinstance(cfg.groq_call_budget, int) and not isinstance(cfg.groq_call_budget, bool)
        else None
    )


settings = load_settings()
_apply_startup_budgets(settings)


# --- Phase 2B S2: rate limits (spec 11.2) ---------------------------------------
# The limiter, slots and search budget are always looked up through the
# limits.get_*() getters at call time (the test fixture swaps them).

def _client_ip(request: Request) -> str:
    hops = settings.trusted_proxy_hops
    return limits.client_ip(request, hops if isinstance(hops, int) else 0)


def _general_admission(request: Request) -> None:
    """Group 1: the general 600/h per-IP limit on every route except
    GET /health. A dependency, not middleware, so its 429s go through the
    ApiError handler inside CORSMiddleware (and preflights are skipped)."""
    if request.url.path == "/health":
        return
    limits.get_limiter().admit_general(_client_ip(request))


def _session_not_found() -> api_errors.ApiError:
    return api_errors.session_not_found()


# B7 (spec 8.1): detail.missing_step for prerequisite_missing
_MISSING_STEP = {"profile_analysis": "profile", "verified": "verify", "matches": "match",
                 "report": "report", "action_plan": "action_plan"}
UNAVAILABLE_RETRY_AFTER_S = 30   # 503 analysis/advisor unavailable (§8.1: 503s carry Retry-After)


def _admit(action: str, request: Request, session_id: Optional[str] = None) -> None:
    """Group 2: every limit for this endpoint, all or nothing."""
    limits.get_limiter().admit(action, _client_ip(request), session_id)


def _admit_new_session(action: str, request: Request):
    """Group 2 for a request that creates a session (both creation paths):
    counted against the 10/h per-IP creation limit and the 500-session cap,
    created inside the limiter's critical section."""
    return limits.get_limiter().admit(action, _client_ip(request),
                                      create_session=True, sessions=sessions)


app = FastAPI(title="Beyond", version="0.1.0-phase1",
              dependencies=[Depends(_general_admission)])
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins or ["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"], allow_headers=["*"],
    expose_headers=["Retry-After"])   # S2: the frontend can read the wait time
api_errors.install(app)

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
    generation: int = 0          # B2 (spec 6.2): a new session starts at generation 0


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
def submit_profile(req: ProfileRequest, request: Request) -> dict:
    # B1 (§4.3): the server minimum rule is checked before any session is
    # created or any endpoint limit is consumed
    if req.profile.is_empty():
        raise api_errors.ApiError(
            422, "empty_profile",
            "Tell us what you're looking for right now. One sentence is enough.")
    if req.session_id:
        # B2 (spec 6.2): an unknown or expired session is a 404, never silently
        # replaced; leaving session_id out still creates a session
        session = sessions.get(req.session_id)
        if session is None:
            raise _session_not_found()
        created = False
    else:
        session = None
        created = True
    try:
        if created:   # counted as a session creation (S2), created atomically
            session = _admit_new_session("profile", request)
        with sessions.lease(session, "profile") as lease:
            if not created:
                _admit("profile", request, session.id)   # inside the lease (B2)
            try:
                analysis = analyzer.analyze(req.profile)
            except limits.LLMBusyError as e:
                # S2: slot contention, not quota: 429 busy, nothing stored
                raise api_errors.busy_error(e.slot, e.retry_after_s)
            except AnalysisError as e:
                # safe diagnostics only: no secrets, no profile content
                raise api_errors.ApiError(
                    503, "analysis_unavailable",
                    "We couldn't complete your profile analysis right now. "
                    "Please try again in a moment.",
                    retryable=True, retry_after_s=UNAVAILABLE_RETRY_AFTER_S,
                    detail={"reason": str(e)[:300], "llm_chain": llm_chain.status()})
            # B1 (§4.2): copied from the request, never taken from the model
            analysis.immediate_priority = req.profile.immediate_priority
            # DQ1: deterministic objective validation against profile input + keyword fallback
            analysis.search_signals.objectives = validate_objectives(
                analysis.search_signals.objectives, req.profile)
            profile_data = req.profile.model_dump(mode="json")
            analysis_data = analysis.model_dump(mode="json")

            def write() -> None:
                session.data["profile"] = profile_data
                session.data["profile_analysis"] = analysis_data

            # B2: success starts the next generation and clears later results;
            # a failure above changes nothing (earlier results stay valid)
            lease.commit(write, new_generation=True)
    except BaseException:
        # D7: a session created by this request is never handed out when the
        # request fails, so remove it instead of leaving an orphan until the TTL
        if created and session is not None:
            sessions.delete(session.id)
        raise
    return {"session_id": session.id, "generation": session.generation,
            "cv_used": False,          # CV upload is deferred (decision D2)
            "analysis": analysis_data}


@app.get("/api/session/{session_id}/analysis")
def get_analysis(session_id: str) -> dict:
    session = sessions.get(session_id)
    if session is None:
        raise api_errors.session_not_found()
    analysis = session.data.get("profile_analysis")
    if analysis is None:
        raise api_errors.not_found("no profile analysis in this session")
    return analysis


# --- B8 (spec 8.2, 6.4): retrieval, so a page reload restores everything with
# GETs only. GETs never take a lease (always allowed, even while an operation
# runs), count as activity, and change nothing.

@app.get("/api/session/{session_id}/report")
def get_report(session_id: str) -> dict:
    session = sessions.get(session_id)
    if session is None:
        raise api_errors.session_not_found()
    report = session.data.get("report")
    if report is None:
        raise api_errors.not_found("no opportunity report in this session yet")
    return report


@app.get("/api/session/{session_id}/action-plan")
def get_action_plan(session_id: str) -> dict:
    session = sessions.get(session_id)
    if session is None:
        raise api_errors.session_not_found()
    plan = session.data.get("action_plan")
    if plan is None:
        raise api_errors.not_found("no action plan in this session yet")
    return plan


@app.get("/api/session/{session_id}/advisor/history")
def get_advisor_history(session_id: str) -> dict:
    session = sessions.get(session_id)
    if session is None:
        raise api_errors.session_not_found()
    from .advisor.chat import MAX_HISTORY_MESSAGES
    history = session.data.get("chat") or []
    return {"messages": [{"role": m.get("role"), "content": m.get("content")}
                         for m in history[-MAX_HISTORY_MESSAGES:]]}


class DiscoverRequest(BaseModel):
    session_id: str
    generation: Optional[int] = None     # B2: must match when sent
    # per-run budget cap (queries); S2: limited to 1-4 at the API only
    max_queries: Optional[int] = Field(default=None, ge=1, le=4)


# --- Phase 2B: Eyes — discovery ---------------------------------------------
# Profile analysis -> SearchIntent -> targeted queries -> Groq browser search
# -> raw UNVERIFIED candidates. POST /api/discover itself returns unverified
# candidates without scoring, verifying, or recommending; official-source
# verification runs separately in Phase 2C (POST /api/verify). Session-only.

@app.post("/api/discover")
def discover(req: DiscoverRequest, request: Request, response: Response) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise api_errors.session_not_found()
    with sessions.lease(session, "discover", generation=req.generation) as lease:
        return _discover_leased(req, request, response, session, lease)


def _discover_leased(req: DiscoverRequest, request: Request, response: Response,
                     session, lease) -> dict:
    analysis_data = session.data.get("profile_analysis")
    if analysis_data is None:
        raise api_errors.prerequisite_missing(
            "no profile analysis in this session — submit a profile first (POST /api/profile)",
            "profile")
    _admit("discover", request, session.id)
    # B5 (spec 7.1): a run that starts moves the generation forward and clears
    # every later result, so anything still in flight from the previous run
    # gets 409 stale_generation; candidate IDs start again at c1
    lease.start_generation()
    analysis = ProfileAnalysis.model_validate(analysis_data)

    intent = SearchIntent.from_analysis(analysis)
    generator = QueryGenerator(max_queries=req.max_queries or 4)
    queries = generator.generate(intent)
    if not queries:
        run = DiscoveryRunResult(status=DiscoveryStatus.NO_CANDIDATES)
        return _discover_commit(
            session, lease, intent, queries, run, shared_budget_exhausted=False,
            note="profile establishes too little to form discovery queries")

    if intent.objectives:
        first_obj = intent.objectives[0]
        type_word = first_obj.type.replace("_", " ")
        field_word = first_obj.field or (intent.target_fields[0] if intent.target_fields else None)
        fallback_query = " ".join(filter(None, [field_word, type_word]))
    else:
        fallback_query = " ".join(filter(None, [
            intent.target_fields[0] if intent.target_fields else None,
            intent.target_degree, "scholarship fellowship"]))
    budget = limits.get_search_budget()
    if budget.exhausted():
        # S2 pre-check (spec 11.2.3): too little shared budget left to start a
        # search. No search; curated leads (if any) still returned, labeled.
        run = DiscoveryRunResult(
            status=DiscoveryStatus.BUDGET_EXHAUSTED,
            candidates=discovery.user_links.discover("").candidates,
            degraded_reason="shared search budget exhausted: "
                            f"{budget.remaining()} tokens left of {budget.total} "
                            "in the rolling 24 h window")
        discovery._try_fallback(run, fallback_query)
        run.status = DiscoveryStatus.BUDGET_EXHAUSTED
        shared_budget_exhausted = True
    else:
        run = discovery.discover_run(
            queries, fallback_query=fallback_query, generation=session.generation
        )
        # Only Beyond's shared budget counts here. A provider-side quota stop
        # (e.g. Groq 429) keeps the existing handling and statuses.
        shared_budget_exhausted = run.shared_budget_stopped
        nothing_live = not any(r.status in ("ok", "no_results") for r in run.query_runs)
        if (shared_budget_exhausted and nothing_live
                and run.status == DiscoveryStatus.FALLBACK_SUCCESS):
            # revision 3: budget_exhausted is enforced at the API level even
            # when the curated fallback answered (its leads stay labeled)
            run.status = DiscoveryStatus.BUDGET_EXHAUSTED
    if run.slot_busy:
        response.headers["Retry-After"] = str(limits.SearchSlotBusyError.retry_after_s)
    return _discover_commit(
        session, lease, intent, queries, run,
        shared_budget_exhausted=shared_budget_exhausted,
        note="all candidates are UNVERIFIED — funding/deadline/eligibility text "
             "is raw discovery context until Phase 2C verification")


def _discover_commit(session, lease, intent: SearchIntent, queries: list[dict],
                     run: DiscoveryRunResult, *, shared_budget_exhausted: bool,
                     note: str) -> dict:
    """Assign IDs, select up to 5 for verification (B5, spec 7.3), store the
    run and answer with the same field set for every outcome."""
    for i, c in enumerate(run.candidates, start=1):   # c1..cN within a generation
        c.candidate_id = f"c{i}"
    selection = select_for_verification(run.candidates, intent,
                                        [q["theme"] for q in queries])
    new_candidates = [c.model_dump(mode="json") for c in run.candidates]
    query_runs = [r.to_dict() for r in run.query_runs]
    selected_ids = list(selection.selected_ids)
    excluded_ids = set(selection.excluded_wrong_type_ids)
    successful_query_statuses = {"ok", "no_results"}
    completed = bool(queries) and len(query_runs) == len(queries) and all(
        q.status in successful_query_statuses for q in run.query_runs
    )
    primary = discovery.primary
    provider = None if primary is None else {
        "name": primary.name,
        "available": primary.available(),
    }

    query_objectives_by_theme: dict[str, set[str]] = {}
    for query_run in run.query_runs:
        if query_run.objective_id and query_run.status in successful_query_statuses:
            query_objectives_by_theme.setdefault(query_run.theme, set()).add(
                query_run.objective_id
            )

    candidate_ids_by_objective: dict[str, set[str]] = {}
    for candidate in run.candidates:
        if not candidate.candidate_id:
            continue
        for theme in candidate.found_in_queries:
            for objective_id in query_objectives_by_theme.get(theme, set()):
                candidate_ids_by_objective.setdefault(objective_id, set()).add(
                    candidate.candidate_id
                )

    objectives = []
    seen_objective_ids = set()
    for objective in [*intent.objectives, *intent.unsearched_objectives]:
        if objective.id in seen_objective_ids:
            continue
        seen_objective_ids.add(objective.id)
        query_indices = [
            index for index, query in enumerate(queries)
            if query.get("objective_id") == objective.id
        ]
        found_ids = sorted(candidate_ids_by_objective.get(objective.id, set()))
        selected_for_objective = sorted(set(found_ids) & set(selected_ids))
        excluded_for_objective = sorted(set(found_ids) & excluded_ids)
        objectives.append({
            "id": objective.id,
            "type": objective.type,
            "horizon": objective.horizon,
            "query_indices": query_indices,
            "attempted_query_indices": [
                query_run.query_index for query_run in run.query_runs
                if query_run.objective_id == objective.id
            ],
            "found_candidate_ids": found_ids,
            "selected_candidate_ids": selected_for_objective,
            "excluded_wrong_type_candidate_ids": excluded_for_objective,
        })

    has_unattributed_fallback_candidates = run.fallback_used and any(
        candidate.source == "curated_source" and not candidate.found_in_queries
        for candidate in run.candidates
    )
    unresolved_objective_ids = (
        None if has_unattributed_fallback_candidates else sorted(
            objective["id"] for objective in objectives
            if objective["horizon"] == "now" and not objective["found_candidate_ids"]
        )
    )
    unsearched_objective_ids = [
        objective.id for objective in intent.unsearched_objectives
    ]
    failed_query_runs = [
        query_run for query_run in run.query_runs
        if query_run.status not in successful_query_statuses
    ]
    unattempted_query_indices = sorted(
        set(range(len(queries)))
        - {query_run.query_index for query_run in run.query_runs}
    )
    limitations = []
    if not completed:
        limitations.append(
            "Discovery did not complete every planned query; results may be incomplete."
        )
    if run.fallback_used:
        limitations.append(
            "Curated fallback was used; fallback candidates are not live-search results."
        )
    if unresolved_objective_ids:
        limitations.append(
            "No candidates were associated with objective IDs: "
            + ", ".join(unresolved_objective_ids)
            + "."
        )
    elif unresolved_objective_ids is None:
        limitations.append(
            "Curated fallback candidates could not be attributed to individual objectives."
        )
    if selection.excluded_wrong_type:
        limitations.append(
            f"{selection.excluded_wrong_type} wrong-type candidate(s) were excluded "
            "from verification."
        )
    if not queries:
        limitations.append(
            "No search query could be formed from the available profile information."
        )

    degraded_reason = ""
    if run.slot_busy:
        degraded_reason = "The shared search slot was unavailable."
    elif shared_budget_exhausted or run.shared_budget_stopped:
        degraded_reason = "The shared search budget was exhausted."
    elif run.fallback_used:
        degraded_reason = "Live discovery was unavailable; curated fallback was used."
    elif failed_query_runs:
        degraded_reason = "One or more discovery queries failed."
    elif not queries:
        degraded_reason = "No discovery query could be formed from the available profile information."

    discovery_record = {
        "provenance_version": 1,
        "status": run.status.value,
        "complete": completed,
        "provider": provider,
        "fallback_used": run.fallback_used,
        "fallback_provider": run.fallback_provider or None,
        "degraded_reason": degraded_reason,
        "shared_budget_exhausted": shared_budget_exhausted,
        "slot_busy": run.slot_busy,
        "discovery_timestamp": utcnow().isoformat(),
        "queries": [
            {
                "query_index": index,
                "theme": query["theme"],
                "query": query["query"],
                "objective_id": query.get("objective_id"),
            }
            for index, query in enumerate(queries)
        ],
        "query_runs": query_runs,
        "tokens_spent": run.tokens_spent,
        "candidate_count": len(run.candidates),
        "selection_statistics": {
            "selected_ids": selected_ids,
            "selected_count": len(selected_ids),
            "unchecked_without_url": selection.unchecked_without_url,
            "excluded_wrong_type": selection.excluded_wrong_type,
            "excluded_wrong_type_ids": sorted(excluded_ids),
        },
        "objectives": objectives,
        "unsearched_objective_ids": unsearched_objective_ids,
        "unresolved_objective_ids": unresolved_objective_ids,
        "failed_query_indices": [q.query_index for q in failed_query_runs],
        "failed_query_categories": sorted({
            q.error_category for q in failed_query_runs if q.error_category
        }),
        "unattempted_query_indices": unattempted_query_indices,
        "limitations": limitations,
    }

    def write() -> None:   # session-only storage of raw candidates
        session.data["candidates"] = new_candidates
        session.data["discovery"] = discovery_record
        session.data["selected_ids"] = selected_ids
        session.data["unchecked_without_url"] = selection.unchecked_without_url

    lease.commit(write)
    return {
        "status": run.status.value,
        "generation": session.generation,
        "fallback_used": run.fallback_used,
        "fallback_provider": run.fallback_provider,
        "degraded_reason": run.degraded_reason,
        "search_intent": intent.model_dump(mode="json"),
        "queries": [{"theme": q["theme"], "query": q["query"]} for q in queries],
        "query_runs": query_runs,
        "tokens_spent": run.tokens_spent,
        "slot_busy": run.slot_busy,
        "retry_after_s": limits.SearchSlotBusyError.retry_after_s if run.slot_busy else None,
        "shared_budget_exhausted": shared_budget_exhausted,
        "selected_ids": list(selection.selected_ids),
        "unchecked_without_url": selection.unchecked_without_url,
        "candidates": new_candidates,
        "note": note,
    }


class VerifyRequest(BaseModel):
    session_id: str
    generation: Optional[int] = None     # B2: must match when sent
    # B6 (spec 7.4): IDs from this run's selected_ids, at most 5; the frontend
    # sends one per request. Absent -> every selected candidate.
    candidate_ids: Optional[list[str]] = Field(default=None, min_length=1, max_length=5)
    limit: int = 3                       # ignored since B6 (kept so old clients validate)


MAX_VERIFY_ATTEMPTS = 3                  # per candidate per generation (B6)
MAX_VERIFY_REQUESTS_PER_GENERATION = 15  # 5 candidates x 3 attempts (B6)
VERIFY_RETRY_AFTER_S = 5                 # the frontend's single automatic retry (spec 7.4)


# --- Phase 2C: verification --------------------------------------------------
# UNVERIFIED candidates -> source resolution -> safe fetch -> grounded extraction
# -> evaluated claims -> VerifiedOpportunity. Never invents facts; conflicts and
# staleness are preserved; results are session-only. No matching/ranking here.

@app.post("/api/verify")
def verify_candidates(req: VerifyRequest, request: Request) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise api_errors.session_not_found()
    with sessions.lease(session, "verify", generation=req.generation) as lease:
        return _verify_leased(req, request, session, lease)


def _verify_leased(req: VerifyRequest, request: Request, session, lease) -> dict:
    """B6 (spec 7.4). Verifies selected candidates, normally one per request.
    Already-verified IDs come back cached (no fetch, no LLM). A temporary
    failure is recorded in verification_failures, never in verified, and
    answers 503 verification_temporarily_unavailable. The request stays atomic
    for verified (S2, spec 11.2.2.4): it's written once, merged by ID, only
    when every pending candidate reached a final outcome."""
    stored = session.data.get("candidates") or []
    if not stored:
        raise api_errors.prerequisite_missing(
            "no discovered candidates in this session — run POST /api/discover first",
            "discover")
    from .schemas import OpportunityCandidate as _OC
    by_id = {c.get("candidate_id"): c for c in stored}
    selected_ids = list(session.data.get("selected_ids") or [])
    ids = list(dict.fromkeys(req.candidate_ids)) if req.candidate_ids else selected_ids
    unknown = set(ids) - set(by_id)
    if unknown:
        raise api_errors.unknown_ids(
            f"unknown candidate ids in this session: {sorted(unknown)}", unknown)
    not_selected = [i for i in ids if i not in selected_ids]
    if not_selected or not ids:
        raise api_errors.ApiError(
            400, "not_selected",
            "Only the opportunities selected in this search can be checked.",
            detail={"candidate_ids": not_selected, "selected_ids": selected_ids})
    single = req.candidate_ids is not None and len(ids) == 1
    done = {v.get("candidate_id"): v for v in session.data.get("verified") or []}
    pending = [i for i in ids if i not in done]
    if not pending:   # everything already verified in this generation
        return _verify_response(ids, done, single, cached=set(ids))

    failures = dict(session.data.get("verification_failures") or {})
    for i in pending:
        attempts = int((failures.get(i) or {}).get("attempts", 0))
        if attempts >= MAX_VERIFY_ATTEMPTS:
            raise api_errors.ApiError(
                409, "retry_limit_reached",
                "We couldn't check this opportunity after several attempts. "
                "Try a new search later.",
                detail={"candidate_id": i, "attempts": attempts})
    n_requests = int(session.data.get("verify_requests") or 0)
    if n_requests >= MAX_VERIFY_REQUESTS_PER_GENERATION:
        raise api_errors.ApiError(
            409, "retry_limit_reached",
            "This search has used all its verification attempts. Run a new search to "
            "check more opportunities.",
            detail={"limit": "verify_requests_per_generation",
                    "max": MAX_VERIFY_REQUESTS_PER_GENERATION})
    _admit("verify", request, session.id)
    lease.commit(lambda: session.data.__setitem__("verify_requests", n_requests + 1))
    try:
        outcomes = verification_service.verify_many_detailed(
            [_OC.model_validate(by_id[i]) for i in pending])
    except limits.SlotBusyError as e:
        # S2 (spec 11.2.2.4): a busy verify slot -> 429 busy, nothing stored
        raise api_errors.busy_error(e.slot, e.retry_after_s)

    transient = [(i, o) for i, o in zip(pending, outcomes) if o.transient]
    if transient:
        for i, o in transient:
            prev = failures.get(i) or {}
            failures[i] = {"kind": "transient", "reason": o.reason[:300],
                           "attempts": int(prev.get("attempts", 0)) + 1}
        lease.commit(lambda: session.data.__setitem__("verification_failures", failures))
        failed_ids = [i for i, _ in transient]
        raise api_errors.ApiError(
            503, "verification_temporarily_unavailable",
            "We couldn't check this opportunity right now. Please try again shortly.",
            retryable=True, retry_after_s=VERIFY_RETRY_AFTER_S,
            detail={"candidate_id": failed_ids[0]} if single
            else {"candidate_ids": failed_ids})

    fresh = {i: o.result.model_dump(mode="json") for i, o in zip(pending, outcomes)}
    merged = {**done, **fresh}
    order = {cid: n for n, cid in enumerate(selected_ids)}
    verified_data = sorted(merged.values(),
                           key=lambda v: order.get(v.get("candidate_id"), len(order)))
    remaining_failures = {k: v for k, v in failures.items() if k not in fresh}

    def write() -> None:   # one commit, only after every candidate succeeded
        session.data["verified"] = verified_data
        session.data["verification_failures"] = remaining_failures

    lease.commit(write)
    return _verify_response(ids, merged, single, cached=set(ids) - set(fresh))


def _verify_response(ids: list[str], by_id: dict, single: bool, *, cached: set) -> dict:
    if single:
        return {"verified": by_id[ids[0]], "cached": ids[0] in cached}
    return {
        "verified": [by_id[i] for i in ids],
        "cached_ids": [i for i in ids if i in cached],
        "n_verified_runs": len([i for i in ids if i not in cached]),
        "note": "verification evidence-based only; CONFLICTING/STALE/UNVERIFIED "
                "statuses are honest outcomes, not failures",
    }



@app.get("/health")
def health() -> dict:
    return {"status": "ok", "phase": "1-foundation"}


@app.post("/api/session", response_model=SessionOut, status_code=201)
def create_session(request: Request) -> SessionOut:
    s = _admit_new_session("session", request)
    return SessionOut(session_id=s.id, expires_in_s=settings.session_ttl_seconds,
                      generation=s.generation)


@app.get("/api/session/{session_id}")
def session_summary(session_id: str) -> dict:
    """Return session progress and persisted discovery provenance.

    Older in-memory sessions predate the provenance record; their missing
    fields remain explicitly unavailable rather than being inferred.
    """
    s = sessions.get(session_id)
    if s is None:
        raise _session_not_found()
    d = s.data
    discovery_state = d.get("discovery")
    return {
        "generation": s.generation,
        "expires_in_s": s.expires_in_s(),
        "op_running": s.op_running,
        "has_analysis": d.get("profile_analysis") is not None,
        "cv": None,                    # CV upload is deferred (decision D2)
        "discovery": None if discovery_state is None else {
            "status": discovery_state.get("status"),
            "selected_ids": list(d.get("selected_ids") or []),
            "unchecked_without_url": int(d.get("unchecked_without_url") or 0),
            "provenance_available": discovery_state.get("provenance_version") == 1,
            "complete": discovery_state.get("complete"),
            "provider": discovery_state.get("provider"),
            "fallback_used": discovery_state.get("fallback_used"),
            "fallback_provider": discovery_state.get("fallback_provider"),
            "degraded_reason": discovery_state.get("degraded_reason"),
            "shared_budget_exhausted": discovery_state.get("shared_budget_exhausted"),
            "slot_busy": discovery_state.get("slot_busy"),
            "discovery_timestamp": discovery_state.get("discovery_timestamp"),
            "queries": discovery_state.get("queries"),
            "query_runs": discovery_state.get("query_runs"),
            "tokens_spent": discovery_state.get("tokens_spent"),
            "candidate_count": discovery_state.get("candidate_count"),
            "selection_statistics": discovery_state.get("selection_statistics"),
            "objectives": discovery_state.get("objectives"),
            "unsearched_objective_ids": discovery_state.get("unsearched_objective_ids"),
            "unresolved_objective_ids": discovery_state.get("unresolved_objective_ids"),
            "failed_query_indices": discovery_state.get("failed_query_indices"),
            "failed_query_categories": discovery_state.get("failed_query_categories"),
            "unattempted_query_indices": discovery_state.get("unattempted_query_indices"),
            "limitations": discovery_state.get("limitations"),
        },
        "verified_ids": [v.get("candidate_id") for v in d.get("verified") or []],
        "failed_ids": sorted((d.get("verification_failures") or {}).keys()),
        "has_report": d.get("report") is not None,
        "has_action_plan": d.get("action_plan") is not None,
        # R1: a complete earlier result set that a failed rerun can restore
        "previous_results": ({"generation": d[LAST_GOOD_KEY]["generation"]}
                             if d.get(LAST_GOOD_KEY) else None),
    }


def _snapshot_results(session) -> None:
    """R1: copy the complete result set (called under the session lock)."""
    session.data[LAST_GOOD_KEY] = {
        "generation": session.generation,
        "data": copy.deepcopy({k: session.data[k] for k in RESULT_KEYS if k in session.data}),
    }


@app.post("/api/session/{session_id}/restore-results")
def restore_results(session_id: str) -> dict:
    """R1 (user decision 2026-11-08): put the last successful result set back
    after a rerun failed, was rate-limited or was interrupted. Runs under a
    lease and starts a new generation, so any request still in flight from the
    abandoned run gets 409 stale_generation. Deterministic; no provider call."""
    session = sessions.get(session_id)
    if session is None:
        raise api_errors.session_not_found()
    with sessions.lease(session, "restore") as lease:
        last = session.data.get(LAST_GOOD_KEY)
        if not last:
            raise api_errors.not_found("There are no earlier results to restore.")
        saved = copy.deepcopy(last["data"])

        def write() -> None:
            for key in RESULT_KEYS:
                if key in saved:
                    session.data[key] = saved[key]
                else:
                    session.data.pop(key, None)
            last["generation"] = session.generation

        lease.commit(write, new_generation=True)
    return session_summary(session_id)


@app.delete("/api/session/{session_id}")
def delete_session(session_id: str) -> dict:
    if not sessions.delete(session_id):
        raise api_errors.session_not_found()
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
        "rate_limits": limits.status(),
    }


class MatchRequest(BaseModel):
    # legacy Phase-1 demo shape (requirements + profile) OR Phase 2D session shape
    requirements: Optional[list[Requirement]] = None
    profile: Optional[ProfileIn] = None
    session_id: Optional[str] = None
    opportunity_ids: Optional[list[str]] = None
    generation: Optional[int] = None     # B2: must match when sent


matching_service = MatchingService()
report_generator = ReportGenerator()
action_plan_generator = ActionPlanGenerator()
advisor_service = AdvisorService(llm_chain)


@app.post("/api/match")
def match(req: MatchRequest, request: Request) -> dict:
    """Deterministic matching. Two shapes (backwards compatible):
    - legacy Phase-1 demo: {requirements, profile}
    - Phase 2D session flow: {session_id, opportunity_ids?} — matches the
      session's verified opportunities against the session's Phase 2A analysis,
      ranks deterministically, preserves all uncertainty. Session-only."""
    if req.session_id is not None:
        return _match_session(req, request)
    if req.requirements is None or req.profile is None:
        raise api_errors.ApiError(
            # kept at 400 (the legacy Phase 1 demo shape; B7 keeps status codes)
            400, "validation_error", "Some of the information sent isn't valid.",
            detail={"fields": {"session_id": "provide either {session_id[, opportunity_ids]} "
                                             "or the legacy {requirements, profile} shape"}})
    assessments = assess_all(req.requirements, req.profile.evidence)
    return {"assessments": [a.model_dump(mode="json") for a in assessments]}


def _match_session(req: MatchRequest, request: Request) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise api_errors.session_not_found()
    with sessions.lease(session, "match", generation=req.generation) as lease:
        return _match_leased(req, request, session, lease)


def _match_leased(req: MatchRequest, request: Request, session, lease) -> dict:
    analysis_data = session.data.get("profile_analysis")
    if analysis_data is None:
        raise api_errors.prerequisite_missing(
            "no profile analysis in this session — submit a profile first (POST /api/profile)",
            "profile")
    verified_data = session.data.get("verified") or []
    if not verified_data:
        raise api_errors.prerequisite_missing(
            "no verified opportunities in this session — run POST /api/verify first",
            "verify")
    analysis = _PA.model_validate(analysis_data)
    verified = [_VO.model_validate(v) for v in verified_data]
    if req.opportunity_ids:
        verified = [v for v in verified
                    if (v.candidate_id or v.candidate.candidate_id) in req.opportunity_ids]
        unknown = set(req.opportunity_ids) - {
            v.candidate_id or v.candidate.candidate_id for v in verified}
        if unknown:
            raise api_errors.unknown_ids(
                f"unknown opportunity ids in this session: {sorted(unknown)}", unknown)
    _admit("match", request, session.id)
    matches = [matching_service.match_one(analysis, v) for v in verified]
    ranked = rank_matches(matches, analysis)
    matches_data = [m.model_dump(mode="json") for m in ranked]
    lease.commit(lambda: session.data.__setitem__("matches", matches_data))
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



class ReportRequest(BaseModel):
    session_id: str
    generation: Optional[int] = None     # B2: must match when sent
    opportunity_ids: Optional[list[str]] = None   # None -> all ranked matches


# --- Phase 2E: Opportunity Report --------------------------------------------
# Pure reporting: consumes the session's 2A analysis, 2C verified opportunities
# and 2D ranked matches. Deterministic; no LLM, no discovery, no verification,
# no re-ranking. Scores/statuses/evidence are copied, never recomputed or
# invented. Session-only storage.

@app.post("/api/report")
def generate_report(req: ReportRequest, request: Request) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise api_errors.session_not_found()
    with sessions.lease(session, "report", generation=req.generation) as lease:
        return _report_leased(req, request, session, lease)


def _report_leased(req: ReportRequest, request: Request, session, lease) -> dict:
    for key, hint in (("profile_analysis", "POST /api/profile"),
                      ("verified", "POST /api/verify"),
                      ("matches", "POST /api/match")):
        if not session.data.get(key):
            raise api_errors.prerequisite_missing(
                f"no {key.replace('_', ' ')} in this session — run {hint} first",
                _MISSING_STEP[key])
    analysis = _PA.model_validate(session.data["profile_analysis"])
    verified = [_VO.model_validate(v) for v in session.data["verified"]]
    matches = [_OM.model_validate(m) for m in session.data["matches"]]
    if req.opportunity_ids is not None:
        if not req.opportunity_ids:
            raise api_errors.unknown_ids("opportunity_ids must be non-empty when provided", [])
        matches = [m for m in matches if m.candidate_id in req.opportunity_ids]
        unknown = set(req.opportunity_ids) - {m.candidate_id for m in matches}
        if unknown:
            raise api_errors.unknown_ids(
                f"unknown opportunity ids in this session: {sorted(unknown)}", unknown)
    _admit("report", request, session.id)
    report = report_generator.generate(
        analysis, matches, verified, discovery=session.data.get("discovery")
    )
    report_data = report.model_dump(mode="json")
    lease.commit(lambda: session.data.__setitem__("report", report_data))
    return report_data


class ActionPlanRequest(BaseModel):
    session_id: str
    generation: Optional[int] = None     # B2: must match when sent
    opportunity_ids: Optional[list[str]] = None   # None -> the ranked 2D set


# --- Phase 2F: Strategic Action Plan -----------------------------------------
# Deterministic planning over the session's 2A analysis + 2E report (which itself
# carries the 2C/2D evidence). No LLM, no discovery, no verification, no
# re-ranking, no invented facts; advice is never presented as an official
# requirement. Session-only storage.

@app.post("/api/action-plan")
def generate_action_plan(req: ActionPlanRequest, request: Request) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise api_errors.session_not_found()
    with sessions.lease(session, "action_plan", generation=req.generation) as lease:
        return _action_plan_leased(req, request, session, lease)


def _action_plan_leased(req: ActionPlanRequest, request: Request, session, lease) -> dict:
    for key, hint in (("profile_analysis", "POST /api/profile"),
                      ("verified", "POST /api/verify"),
                      ("matches", "POST /api/match"),
                      ("report", "POST /api/report")):
        if not session.data.get(key):
            phase = {"report": "Phase 2E report", "matches": "Phase 2D matches",
                     "verified": "Phase 2C verified opportunities",
                     "profile_analysis": "Phase 2A profile analysis"}[key]
            raise api_errors.prerequisite_missing(f"{phase} is required. Run {hint} first.",
                                                  _MISSING_STEP[key])
    analysis = _PA.model_validate(session.data["profile_analysis"])
    report = OpportunityReport.model_validate(session.data["report"])
    if req.opportunity_ids is not None:
        if not req.opportunity_ids:
            raise api_errors.unknown_ids("opportunity_ids must be non-empty when provided", [])
        known = {e.candidate_id for e in report.entries}
        unknown = set(req.opportunity_ids) - known
        if unknown:
            raise api_errors.unknown_ids(
                f"unknown opportunity ids in this session: {sorted(unknown)}", unknown)
        report.entries = [e for e in report.entries
                          if e.candidate_id in req.opportunity_ids]
        for i, e in enumerate(report.entries, start=1):
            e.rank = i                       # keep relative order, renumber
    _admit("action_plan", request, session.id)
    plan = action_plan_generator.generate(analysis, report)
    plan_data = plan.model_dump(mode="json")
    def write_plan() -> None:
        session.data["action_plan"] = plan_data
        # R1: a plan built on a report with at least one checked opportunity
        # completes a successful analysis: keep it as the last good result set
        if (session.data.get("report") or {}).get("entries"):
            _snapshot_results(session)

    lease.commit(write_plan)
    return plan_data


class AdvisorChatRequest(BaseModel):
    session_id: str
    message: str
    opportunity_id: Optional[str] = None
    generation: Optional[int] = None     # B2: must match when sent


# --- Phase 2G: Strategic Advisor Chat ----------------------------------------
# Decision-support over the session's 2A-2F context via the existing LLM chain.
# No discovery, no verification, no scoring, no mutation of any stored output.
# Conversation history is bounded and session-only. Advice is never presented
# as verified fact; the advisor is a strategic advisor, not a web researcher.

@app.post("/api/advisor/chat")
def advisor_chat(req: AdvisorChatRequest, request: Request) -> dict:
    session = sessions.get(req.session_id)
    if session is None:
        raise api_errors.session_not_found()
    # B2: the lease also makes it one message at a time per session
    with sessions.lease(session, "advisor", generation=req.generation) as lease:
        return _advisor_leased(req, request, session, lease)


def _advisor_leased(req: AdvisorChatRequest, request: Request, session, lease) -> dict:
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
            raise api_errors.prerequisite_missing(f"{phase} is required. Run {hint} first.",
                                                  _MISSING_STEP[key])
    if not req.message.strip():
        raise api_errors.message_invalid("message must be non-empty")
    if len(req.message) > 2000:
        raise api_errors.message_invalid("message exceeds 2000 characters")
    valid_ids = {e.get("candidate_id") for e in session.data["report"].get("entries", [])
                 if e.get("candidate_id")}
    if req.opportunity_id is not None and req.opportunity_id not in valid_ids:
        raise api_errors.unknown_ids(
            f"opportunity_id '{req.opportunity_id}' is not in this session's report",
            [req.opportunity_id])
    _admit("advisor", request, session.id)
    verified_for_advisor = [
        v for v in (_VO.model_validate(v) for v in session.data["verified"])
        if (v.candidate_id or v.candidate.candidate_id) in valid_ids
    ]
    matches_for_advisor = [
        m for m in (_OM.model_validate(m) for m in session.data["matches"])
        if m.candidate_id in valid_ids
    ]
    report_for_context = OpportunityReport.model_validate(session.data["report"])
    recommended_ids = set(recommendation_buckets(
        report_for_context, matches_for_advisor
    )["recommended_application_target_ids"])
    context = build_advisor_context(
        _PA.model_validate(session.data["profile_analysis"]),
        verified_for_advisor,
        matches_for_advisor,
        report_for_context,
        _AP.model_validate(session.data["action_plan"]),
        focus_opportunity_id=req.opportunity_id,
        discovery=session.data.get("discovery"))
    # the advisor works on a copy of the history; it's written back only
    # through the lease's commit (session still live, generation unchanged)
    draft = SimpleNamespace(data={"chat": [dict(m) for m in session.data.get("chat") or []]})
    try:
        response = advisor_service.chat(draft, req.message, context,
                                        valid_ids, req.opportunity_id,
                                        recommended_ids=recommended_ids)
    except limits.LLMBusyError as e:
        # S2: contention, not quota; the message isn't added to the history
        raise api_errors.busy_error(e.slot, e.retry_after_s)
    except AdvisorError as e:
        raise api_errors.ApiError(
            503, "advisor_unavailable",
            "The advisor is unavailable right now. Your message wasn't lost; please "
            "try again in a moment.",
            retryable=True, retry_after_s=UNAVAILABLE_RETRY_AFTER_S,
            detail={"reason": str(e)[:300]})
    def write_chat() -> None:
        session.data["chat"] = draft.data["chat"]
        last = session.data.get(LAST_GOOD_KEY)
        if last and last["generation"] == session.generation:
            last["data"]["chat"] = copy.deepcopy(draft.data["chat"])

    lease.commit(write_chat)
    return response.model_dump(mode="json")
