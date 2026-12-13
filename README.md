<div align="center">

# Beyond

### See further. Go further.

**Opportunity intelligence for students who want more than a list of links.**

Beyond helps students discover opportunities they may not know exist, understand whether they are actually a fit, and turn promising opportunities into concrete next steps.

</div>

---

## Why Beyond?

Finding a good scholarship, fellowship, research program, internship, or competition is rarely just a search problem.

Students often face three separate problems:

1. **Discovery** — the opportunity exists, but they never hear about it.
2. **Fit** — they find it, but cannot quickly tell whether their profile matches.
3. **Action** — they are interested, but do not know what to prepare, what is missing, or what to do next.

Beyond is designed around the full path:

> **Discover → Understand → Prioritize → Prepare → Act**

The goal is not to give students more links.  
The goal is to help them make **better opportunity decisions**.

---

## What makes Beyond different?

### ⌕ Discovery beyond a fixed database

Beyond is designed to search the wider internet rather than depend only on a predefined opportunity registry.

Search can target:

- Scholarships and fully funded degrees
- Department-level and faculty funding
- Fellowships
- Research internships
- Summer schools and bootcamps
- Competitions and innovation programs
- Corporate student programs
- Foundations and regional programs
- Women-in-STEM opportunities when relevant
- Lesser-known and emerging opportunities

The search strategy is shaped by the student's profile, goals, constraints, and preparation gaps.

### ✓ Discovery is not treated as truth

Search results are **candidates**, not verified facts.

Beyond separates:

**Discovery**
→ finding potentially relevant opportunities

from

**Verification**
→ checking official sources for claims such as eligibility, funding, deadlines, and application links.

The system should never invent an opportunity, deadline, funding package, eligibility requirement, or official application URL.

### ◎ Ranking by fit, not prestige

A famous opportunity is not automatically the best opportunity.

Beyond is intended to prioritize opportunities according to the student's actual profile and objectives, including:

- Academic background
- Technical capabilities
- Career direction
- Leadership and impact
- Geographic constraints
- Funding requirements
- Eligibility
- Preparation gaps
- Application readiness

---

## The core idea

Beyond has two complementary sides.

### ◈ The Brain — Understand the student

Profile analysis turns raw information into a structured picture of:

- Strengths
- Technical capabilities
- Academic background
- Leadership and impact
- Career direction
- Competitive positioning
- Gaps
- Preparation priorities

### ◉ The Eyes — See what is out there

Opportunity discovery searches beyond a fixed list, generates profile-specific search signals, finds candidate opportunities, and preserves their provenance for later verification.

The two sides then work together:

```mermaid
flowchart TD
    A[Student Profile] --> B[Profile Analysis<br/>THE BRAIN]
    B --> C[Search Intent]
    C --> D[Opportunity Search<br/>THE EYES]
    D --> E[Candidates]
    E --> F[Verification]
    F --> G[Verified Opportunity Evidence]
    G --> H[Opportunity Report]
    H --> I[Strategic Action Plan]
    I --> J[Advisor Chat]
```

---

## v1

### 01 — Strategic Profile Analysis

The student can provide information such as:

- CV
- Personal story
- Primary field
- Career goals
- Immediate priorities

Beyond converts that information into a structured strategic profile rather than a generic summary.

### 02 — Personalized Opportunity Scout

Beyond searches for opportunities relevant to the student's actual profile.

Each candidate is intended to carry:

- Opportunity name
- Organization
- Opportunity type
- Why it was discovered
- Source URL
- Discovery query
- Source type
- Discovery status

Candidates remain explicitly **unverified** until the verification stage.

### 03 — Strategic Action Plan

The final system is intended to move beyond recommendations and identify:

- Preparation gaps
- Quick wins
- Application materials
- Skills to strengthen
- Networking priorities
- Portfolio priorities
- Short- and medium-term actions
- A practical roadmap

### 04 — Strategic Advisor

A contextual advisor will use the student's current session data, opportunity findings, and action plan to help answer strategic questions and decide what to do next.

---

## Current development state

Beyond is being developed incrementally rather than as a single large build.

### Completed

- Backend architecture and provider abstractions
- Anonymous, session-only data handling
- LLM provider fallback chain
- Structured profile-analysis contract
- Strategic Profile Analysis endpoint
- Profile analysis validation and recovery
- Groq Browser Search integration
- Opportunity-discovery abstractions
- Provenance-aware candidate opportunity schema
- Mocked test coverage for the completed stages

### Current phase

**Phase 2B — Search Intent + Opportunity Discovery**

The current focus is to connect the structured profile analysis to real, profile-specific opportunity discovery.

The phase deliberately stops before:

- opportunity verification
- deadline extraction
- funding verification
- eligibility verification
- opportunity matching
- final recommendations

Those are separate stages.

---

## Architecture

Beyond uses a provider abstraction so the product is not tightly coupled to a single inference model.

### Inference

```text
Groq — openai/gpt-oss-120b
          │
          ▼
Groq — openai/gpt-oss-20b
          │
          ▼
Groq — qwen/qwen3.8-27b
          │
          ▼
Cloudflare Workers AI
          │
          ▼
OpenRouter :free models
```

The chain is designed around the project's **$0 development constraint** and graceful degradation.

### Web discovery

```text
Groq Browser Search
        │
        ▼
Candidate Opportunities
        │
        ▼
Official-source Verification
        │
        ▼
Verified Evidence
```

Discovery and verification are intentionally separate. A search result is not automatically considered authoritative.

---

## Engineering principles

### Evidence first

Important opportunity claims should be traceable to sources.

### Explicit uncertainty

The system should distinguish between:

- verified
- unverified
- conflicting
- expired
- unavailable

rather than presenting uncertain information as fact.

### Profile-specific search

Search queries should be generated from the student's actual situation instead of relying on generic searches such as:

> “best scholarships for computer science students”

### Fit over fame

The system should not optimize only for prestigious or highly visible programs.

### Graceful degradation

If a provider or discovery budget is unavailable, Beyond should degrade transparently rather than silently returning stale or fabricated information.

### Session-only privacy

The v1 design does not require accounts or a persistent student profile.

Student information is intended to remain available only for the active session and is not designed to become a permanent database of personal profiles.

---

## Technology

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| LLM inference | Groq + provider abstraction |
| Web discovery | Groq Browser Search |
| Validation | Pydantic / structured schemas |
| Testing | Pytest |
| Frontend | Browser-based web interface |
| Data persistence | None for student profiles in v1 |
| Deployment goal | Free-tier infrastructure |
| Development constraint | $0 / no paid APIs / no required local model |

Beyond is intended to work from a browser. Students should not need to install Ollama or download an AI model locally.

---

## Privacy

Beyond's v1 is intentionally designed without accounts.

The system is designed around:

- No persistent student profiles
- No permanent CV storage
- No persistent chat history
- No background monitoring
- Session-only analysis
- Temporary processing of uploaded documents
- Minimal retention of user information

External AI/search providers may process requests required to provide the service. The final product should clearly disclose this rather than implying that all processing happens locally.

---

## Rate limits and running the backend

The backend protects the shared Groq quota with rate limits and concurrency limits. They are always on: no environment variable or setting turns them off.

| Action | Per session | Per IP address |
|---|---|---|
| Every request except `GET /health` | — | 600 per hour |
| Creating a session (`POST /api/session`, or `POST /api/profile` without a session) | — | 10 per hour, both paths counted together |
| `POST /api/profile` | 6 per hour | 20 per hour |
| `POST /api/discover` | 2 per hour | 4 per hour |
| `POST /api/verify` | — | 60 per hour |
| `POST /api/match`, `/api/report`, `/api/action-plan` | 30 per hour each | — |
| `POST /api/advisor/chat` | 30 per hour | 60 per hour |

- Every limit is an exact rolling one-hour window. Rejected requests aren't counted.
- At most 500 sessions can be active at once.
- At most 1 live search, 3 model requests and 2 verifications run at the same time.
- Live searches also stop when the shared rolling 24-hour search budget (`DISCOVERY_TOKEN_BUDGET`) is nearly used up. This is a best-effort guard: it resets when the backend restarts and counts only search tokens. Groq's own quota remains the real limit.

When a limit applies, the response carries a `Retry-After` header in seconds:

| Response | Meaning |
|---|---|
| `429` `rate_limited` | A limit above was reached. |
| `429` `busy` | No model or verification slot was free in time. |
| `503` `server_at_capacity` | The session cap was reached (`detail.resource: "sessions"`), or too many clients are being tracked (`"rate_limit_tracking"`). |
| `200` with status `search_busy` | Discovery couldn't get the search slot. Curated leads are still returned, labeled as curated. |

These newer errors use the shape `{"error": {"code", "message", "retryable", "detail"}}`. Older errors still use `{"detail": ...}` until they are converted, so clients must accept both.

`GET /health` is outside every limit. `GET /api/status` reports the configured limits under `rate_limits`.

### Run exactly one worker

All counters, slots, the search budget and the sessions live in the memory of a single process. Start the backend with one worker, from the repository root:

```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

With several workers, every limit and the budget would be multiplied by the number of workers, and sessions would be split between them. The app can't detect this reliably, so don't change `--workers`.

A restart resets every counter and the budget, and clears all sessions.

### Behind a reverse proxy: `TRUSTED_PROXY_HOPS`

By default (`TRUSTED_PROXY_HOPS=0`), the client address is the TCP peer address. Behind a proxy, every user then shares the proxy's address and its per-IP limits.

Set `TRUSTED_PROXY_HOPS` to the number of trusted proxies in front of the backend. The client address is then read from the `X-Forwarded-For` entry that many places from the right. The value must be a whole number of 0 or more.

**Risk:** if you set it above 0 without that many real, trusted proxies in front of the backend, any client can fake its address and escape the per-IP limits. The per-session limits and the search budget still apply.

---

## Cross-platform goal

Beyond is a browser-based product.

The development environment is primarily Windows, but the project is intended to remain straightforward to run on:

- Windows
- Ubuntu / Linux
- macOS

A user should ultimately need only:

```text
Browser
   ↓
Beyond
```

rather than a local AI runtime.

---

## Project structure

```text
Beyond/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── schemas.py
│   │   ├── sessions.py
│   │   ├── main.py
│   │   ├── llm/
│   │   ├── discovery/
│   │   ├── verification/
│   │   └── matching/
│   └── tests/
│
├── frontend/
│   └── index.html
│
├── docs/
│   ├── ARCHITECTURE.md
│   └── icons/
│
├── phase0.5/
│   └── model_tests.py
│
├── .env.example
├── .gitignore
├── PROGRESS.md
└── README.md
```

---

## Roadmap

```text
Phase 1
Foundation
   │
   ▼
Phase 2A
Strategic Profile Analysis
   │
   ▼
Phase 2B
Search Intent + Discovery
   │
   ▼
Phase 2C
Opportunity Verification
   │
   ▼
Phase 2D
Opportunity Matching + Ranking
   │
   ▼
Phase 2E
Action Plan + Advisor + UI
   │
   ▼
v1
```

The architecture is intentionally staged so that discovery, verification, matching, and advice can be tested independently.

---

<div align="center">

### Beyond

**See further. Go further.**

Built to help students find opportunities they might otherwise never see — and turn them into action.

</div>
