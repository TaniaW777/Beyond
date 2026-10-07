# Beyond

**See further. Go further.** An AI opportunity-intelligence platform: it analyzes a
user's profile, discovers real opportunities dynamically from the wider web, verifies
them against official sources, and compares requirements with the user's evidence to
produce honest matches, gaps, and preparation advice.

Status: **Phase 1 — technical foundation** (complete, awaiting approval for Phase 2).
The four v1 features (Profile Analysis, Opportunity Scout Report, Action Plan,
Advisor Chat) are **not built yet** by design.

## Hard constraints (non-negotiable)

- **$0 budget**: no paid services, cards, credits, subscriptions, ever.
- **Privacy**: session-only. No accounts, no persistent profiles/CV/chat storage.
  Nothing personal survives the session (in-memory store with TTL).
- **Honesty**: never fabricate opportunities, URLs, deadlines, funding, or eligibility.
  Every claim carries a status (`verified`/`unverified`/`missing`/`conflicting`/`stale`),
  a source URL, and — when verified — a verbatim quote. Cached/registry data is never
  presented as freshly discovered.

## Repository layout

```
backend/            FastAPI application
  app/
    config.py       environment-variable management + validation
    schemas.py      core data structures (Profile, Claim, OpportunityCandidate, ...)
    sessions.py     session-only in-memory store (TTL, no persistence)
    main.py         FastAPI app: /health, /api/status, /api/session, /api/match
    llm/            LLM provider abstraction + Groq provider + failover chain
    discovery/      discovery provider abstraction + Groq browser search + user links
    verification/   verification layer abstraction + HTTP-fetch primitive
    matching/       requirement/evidence matching (deterministic seed)
  tests/            32 tests, fully mocked (no network, no paid services)
frontend/           minimal stub (single HTML page) for the future UI
phase0.5/           feasibility evidence (experiments, reports) — read-only history
docs/ARCHITECTURE.md
```

## Running locally

```bash
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # Windows; use .venv/bin/pip elsewhere
copy ..\.env.example .env                       # fill in GROQ_API_KEY (never commit .env)
.venv/Scripts/python -m uvicorn app.main:app --reload
```

API at http://127.0.0.1:8000/docs — open `frontend/index.html` for the stub UI.

Tests: `cd backend && .venv/Scripts/python -m pytest -q`

## Feasibility evidence

See `PROGRESS.md`, `phase0.5/RESULTS.md`, `phase0.5/DISCOVERY_DECISION.md`,
`phase0.5/FALLBACKS.md`. Key measured outcomes: Groq free tier validated for inference
(quality tests A–E passed on gpt-oss-120b/20b, qwen3.8-27b); Groq browser search
validated as the discovery backbone but rationed (~1–2 discovery runs/day at $0);
no second free dynamic-search provider exists (do not invent one).
