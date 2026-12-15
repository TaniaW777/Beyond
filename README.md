<p align="center">
  <img src="frontend/public/assets/ad021.svg" alt="Beyond logo" width="130">
</p>

<h1 align="center">Beyond</h1>

<p align="center"><strong>Analyze. Discover. Verify. Plan.</strong></p>

<p align="center">
  A session-only career and academic opportunity advisor that turns four free-text
  inputs into structured objectives, official-source-verified opportunities,
  deterministic fit rankings, an action plan, and a grounded advisor chat.
</p>

<p align="center">
  <img alt="Python 3.13" src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI 0.142.2" src="https://img.shields.io/badge/FastAPI-0.142.2-009688?logo=fastapi&logoColor=white">
  <img alt="Pydantic v2" src="https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white">
  <img alt="React 19" src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black">
  <img alt="TypeScript 5.9" src="https://img.shields.io/badge/TypeScript-5.9-3178C6?logo=typescript&logoColor=white">
  <img alt="Tailwind CSS 4" src="https://img.shields.io/badge/Tailwind%20CSS-4-06B6D4?logo=tailwindcss&logoColor=white">
  <img alt="Vite 8" src="https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white">
  <img alt="Groq LLM & Search" src="https://img.shields.io/badge/Groq-LLM%20%26%20Search-F55036">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/badge/License-MIT-blue"></a>
  <a href="#known-limitations-and-release-gates"><img alt="Status Local Prototype" src="https://img.shields.io/badge/Status-Local%20Prototype-yellow"></a>
</p>

<p align="center">
  <a href="#about-beyond">Overview</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#architecture-and-data-flow">Architecture</a> ·
  <a href="#getting-started">Getting Started</a> ·
  <a href="#api-overview">API Overview</a> ·
  <a href="#testing-diagnostics-and-ci">Testing</a> ·
  <a href="#license-and-third-party-credits">License</a>
</p>

> **Project status:** Offline backend (`1,043 passed`) and frontend (`241 passed`) suites pass with deterministic mocks/loopback servers, and the local web application runs as a single-session prototype. There is no public cloud deployment yet, live Groq end-to-end validation remains partial (`DQ9` Journey 2 hit an unresolved internship `browser_search` HTTP `400`), and several planned features (CV upload, Weekly Mission generation, PDF export, and user accounts) are deferred.

---

## Contents

- [About Beyond](#about-beyond)
- [Screenshots](#screenshots)
- [Who Uses Beyond](#who-uses-beyond)
- [Features and Scope](#features-and-scope)
- [Technology Choices and Trade-offs](#technology-choices-and-trade-offs)
- [Architecture and Data Flow](#architecture-and-data-flow)
- [Privacy, Data Handling, and Security](#privacy-data-handling-and-security)
- [Project History and Maintainer](#project-history-and-maintainer)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Environment Variables and Configuration](#environment-variables-and-configuration)
- [Troubleshooting](#troubleshooting)
- [API Overview](#api-overview)
- [Testing, Diagnostics, and CI](#testing-diagnostics-and-ci)
- [Known Limitations and Release Gates](#known-limitations-and-release-gates)
- [Documentation Index](#documentation-index)
- [License and Third-Party Credits](#license-and-third-party-credits)

---

## About Beyond

**The problem.** Students and early-career applicants searching for scholarships, fellowships, internships, research placements, or graduate programs encounter scattered announcements, unclear eligibility rules, and general-purpose AI tools that confidently invent programs, deadlines, or funding packages.

**How Beyond solves it.** Beyond guides an applicant through a six-stage, session-only pipeline without user accounts or permanent databases:

1. **Structured intake and review** (`/start`, `/review`) — Applicants answer four free-text prompts covering their background story, field of interest, career goals, and immediate priority, then review their inputs before launching analysis.
2. **Profile analysis** (`POST /api/profile`) — An LLM extracts structured goals using an 11-type objective taxonomy (`scholarship`, `fellowship`, `internship`, `degree_program`, `research_position`, `training`, `competition`, `grant`, `job`, `part_time_job`, `other`), alongside constraints and readiness signals.
3. **Bounded candidate discovery** (`POST /api/discover`) — Searches run through Groq `browser_search` (falling back to a curated Opportunities for Youth HTML source only when primary search fails or hits quota) and return explicitly **unverified** candidates alongside per-query status.
4. **SSRF-safe official verification** (`POST /api/verify`) — Up to five selected candidate URLs are fetched once each over an SSRF-hardened HTTP client and checked for verbatim evidence snippets on HTML pages before matching begins.
5. **Deterministic matching, reporting, and planning** (`POST /api/match`, `/api/report`, `/api/action-plan`) — Eligibility rules, weighted fit dimensions, and a two-horizon action plan (`30-day` immediate steps and `3–6 month` preparation) are calculated deterministically on the backend.
6. **Grounded advisor chat** (`POST /api/advisor/chat`) — Applicants can ask follow-up questions over their current session context, filtered by a deterministic output guard that prevents recommending excluded items or inventing unverified opportunities.

**Core separation of concerns.** Language models handle unstructured text extraction, search execution, and conversational phrasing; eligibility exclusions, numerical scoring, session lifecycles, SSRF checks, rate limits, and advisor grounding are enforced deterministically on the server.

---

## Screenshots

Captured directly from the local running web interface (`http://127.0.0.1:8443/`, `1440x900` desktop viewport) with no mockups, no code changes, and no Groq API requests:

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/landing-page.png" alt="Beyond landing page hero view" width="100%">
      <br><sub><strong>Landing page (<code>/</code>):</strong> Hero header, navigation links, value proposition, and campus card.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/landing-filters.png" alt="Beyond interactive exploration filters on landing page" width="100%">
      <br><sub><strong>Interactive filters (<code>/#opportunities</code>):</strong> <code>Interest or field</code> dropdown open over the three illustrative cards.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/profile-intake.png" alt="Beyond profile intake form with disabled CV card" width="100%">
      <br><sub><strong>Profile intake (<code>/start</code>):</strong> Ephemeral session banner, disabled CV card, and structured text inputs.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/profile-review.png" alt="Beyond profile review step before analysis" width="100%">
      <br><sub><strong>Profile review (<code>/review</code>):</strong> Client review step with sample academic inputs before submitting to <code>POST /api/profile</code>.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/guide-navigation.png" alt="Beyond method guide with sticky table of contents" width="100%">
      <br><sub><strong>Method guide (<code>/guide</code>):</strong> Sticky left <code>IN THIS REPORT</code> navigation highlighting the active section.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/mission-deferred.png" alt="Beyond Weekly Mission screen displaying deferred status" width="100%">
      <br><sub><strong>Deferred screen (<code>/mission</code>):</strong> Displays `"Weekly Mission is planned for a later version."` and links to the advisor and action plan.</sub>
    </td>
  </tr>
</table>

> **Omitted screenshots:** Live pipeline result screens (`/profile`, `/opportunities`, `/opportunity`, `/action-plan`, `/advisor`) require outgoing Groq API calls to populate real responses, so they were omitted under offline documentation rules rather than filled with synthetic mocks.

---

## Who Uses Beyond

Beyond is designed around an ephemeral, single-user session with no sign-in, organization accounts, or administrative roles. Typical workflows include:

| Applicant Scenario | What They Do in Beyond | Expected Result |
|---|---|---|
| **Funded study / scholarship applicant** | Submits an immediate priority (e.g., funded Master's in ML/AI), academic background, and goals | Receives extracted profile gaps, verified degree/scholarship/assistantship candidates, fit percentages, and a concrete preparation plan |
| **Internship or career applicant** | Targets paid internships, fellowships, or training programs within a specific field or timeline | Separates confirmed compensation/eligibility claims on official HTML pages from unverified discovery text |
| **Multi-objective explorer** | Combines an immediate target with longer-term career aspirations | Preserves immediate objectives alongside `"later"` career goals without conflating incompatible opportunity types |
| **Iterative applicant** | Updates inputs via `/edit-inputs` or restores previous results via `/recover` after a browser reload or failed rerun | Starts a clean server generation while keeping client `sessionStorage` drafts and `last_good` session snapshots intact |
| **Landing-page visitor (`/`)** | Filters the three clearly labeled illustrative example cards by field, study level, or location and reads `/guide` | Previews Beyond's evaluation approach before beginning a backend session |

---

## Features and Scope

### Implemented Features

- **Interactive landing exploration (`/`):** Accessible dropdown filters (`Interest or field`, `Study level`, `Location`) supporting keyboard, mouse, and touch interaction, plus text search across three static illustrative cards (`Scholarship`, `Internship`, `Training program` labeled `ILLUSTRATIVE EXAMPLE · NOT A LIVE LISTING`). Live discovery always runs inside a session from `/start`.
- **Four-field intake and resilience (`/start`, `/review`, `/edit-inputs`, `/recover`):** Validates `immediate_priority` (required) alongside `personal_story_background`, `target_fields_specializations`, and `career_goals`. Browser `sessionStorage` and a server-side `last_good` snapshot preserve work across reloads (`R2`), failed reruns (`R1`), and session expiration notices (`R4`).
- **Profile analysis (`/profile`):** Runs `ProfileAnalyzer` with deterministic objective validation and long-term `career_goals` (`horizon='later'`) preservation, highlighting academic readiness, strengths, and missing evidence.
- **Discovery and pre-verification selection (`/opportunities`):** Executes up to four queries via `GroqSearchProvider` (`browser_search`), invokes `OfyFallbackProvider` strictly when the primary provider fails or hits quota, reports per-source outcomes (`success`, `failed`, `skipped`, `empty`) and excluded wrong-type candidates, and selects at most `5` URL candidates (`MAX_PER_HOST = 2`) deterministically.
- **SSRF-safe verification (`/opportunity`):** Validates candidate URLs and extracts HTML body text (capped at `12,000` prompt characters for claim extraction), preserving qualifiers (`up to`, `competitive`, `subject to availability`) verbatim without upgrading ambiguous funding mentions into `"fully funded"`.
- **Deterministic scoring, reporting, and action plan (`/action-plan`):** Evaluates 9 weighted dimensions (`degree_level: 20`, `field: 20`, `career_direction: 15`, `citizenship_eligibility: 15`, `funding: 15`, `deadline: 5`, `research: 5`, `professional_experience: 5`, `leadership_impact: 5`; `TOTAL_WEIGHT = 105`) plus 4 unweighted eligibility modifiers (`graduation_timing`, `academic_requirements`, `language_requirements`, `objective_alignment`), enforcing strong-target floors (`compatibility_score >= 50`, `confidence_score >= 40`) and producing `30-day` / `3–6 month` plans.
- **Grounded advisor chat (`/advisor`) and interactive guide (`/guide`):** Uses 5-stage deterministic context compaction and an output guard checking all response fields (`answer`, `key_considerations`, `facts_used`, `uncertainties`, `next_steps`, `disclaimer`). `/guide` includes a sticky desktop table of contents with scroll tracking.

### Existing Routes with Deferred Functionality & Planned Scope

| Feature / Route | Current State in Codebase |
|---|---|
| **Weekly Mission (`/mission`)** | Route exists in the frontend, but renders a deferred informational notice (`"Weekly Mission is planned for a later version."`) with navigation links to `/advisor` and `/action-plan`. No mission generation is implemented. |
| **CV Upload & Parsing (`/start`, `/review`)** | Disabled in the intake UI (`CV upload is coming later`); `/api/profile` always returns `cv_used: false`. |
| **PDF / Document Verification** | `SafeHttpFetcher` and `EvidenceExtractor` inspect static HTML text only; PDF and DOCX attachments and client-side JS portals are not parsed. |
| **PDF / Report Export** | No download/export controls are exposed; results exist only in the active browser session. |
| **Accounts, Auth & Persistent History** | No login, user database, Redis, or multi-worker synchronization exists; data expires in RAM after `SESSION_TTL_SECONDS` or process restart. |
| **Opportunity-Scoped Advisor Focus** | `POST /api/advisor/chat` accepts `opportunity_id`, but the frontend UI only issues session-wide questions. |
| **Secondary LLM Providers** | Cloudflare Workers AI and OpenRouter `:free` entries in `LLM_CHAIN` are unimplemented placeholders and fail fast at startup if configured. |

---

## Technology Choices and Trade-offs

### Technology Stack

| Layer | Technology | Role in Beyond | Why This Choice |
|---|---|---|---|
| **Frontend** | **React 19 + TypeScript 5.7 + Tailwind CSS 4** | Single-page web app covering landing and 12 bound screens | Strict compile-time checking against backend API schemas (`frontend/src/api/types.ts`) and clean component composition |
| **Bundling & Dev Server** | **Vite 8 + pnpm 10** (`frontend/.mise.toml` targets Node `22`, pnpm `10.34.3`) | Development server on `:8443` with same-origin `/api` proxy to `:8000` | Avoids CORS friction in development while emitting a lightweight static production bundle (`vite build`) |
| **Frontend Tests & Format** | **Vitest 5 + Testing Library + jsdom + oxfmt** | Route, form validation, API contract, pipeline, and UI interaction suites | Executes full DOM and mocked network interaction suites locally without a live browser or Groq key |
| **Fonts** | **Self-hosted Inter & Lora WOFF2** | Editorial UI typography in `frontend/public/fonts/` | Removes third-party font CDN requests during runtime |
| **Backend API** | **Python 3.13 + FastAPI + Uvicorn + Pydantic v2** | REST API, admission dependencies, OpenAPI `/docs`, schema validation | Pydantic models enforce canonical types (`ObjectiveType`, `ClaimCategory`) and field-level `422` validation errors |
| **SSRF & HTTP** | **stdlib `urllib` + `dnspython` (`safe_http.py`); `httpx` in tests** | Outbound verification fetches (`safe_http.py`); `httpx` for FastAPI `TestClient` | Explicit DNS resolution and socket pinning prevent DNS rebinding and private-network SSRF |
| **LLM & Search** | **Groq API (`LLM_CHAIN` + `browser_search`)** | Profile extraction, web discovery search, HTML evidence extraction, advisor chat | Structured JSON support and built-in search tooling behind deterministic failover and budget caps |
| **Backend Tests & CLI** | **pytest (`backend/requirements-dev.txt`) + `dq9_report.py`** | 45 offline test files plus three-objective session diagnostic tool | Validates SSRF isolation, rolling limits, concurrency locks, scoring math, and simulated `DQ9` journeys offline |

### Key Architectural Decisions and Trade-offs

- **Single-process in-memory state (`--workers 1`) instead of a database/Redis:** Keeping sessions, limits, slots, and token/call ledgers in Python memory avoids database setup and ensures profile data is transient. *Trade-off:* horizontal scaling is impossible in v1, and restarts erase all active sessions.
- **SSRF-guarded static HTML fetching instead of headless browser scraping:** Explicit URL validation, DNS IP filtering, redirect re-checking, and size/deadline bounds prevent SSRF and memory exhaustion. *Trade-off:* JS-rendered SPAs and binary PDF/DOCX files cannot be verified automatically.
- **Deterministic matching (`TOTAL_WEIGHT = 105`) and advisor output filtering instead of pure LLM scoring/chat:** Computing scores and gating advisor targets deterministically avoids silent hallucinations and score inflation. *Trade-off:* conservative pattern guards can neutralize ambiguous phrasings on lower-fit or unverified programs.
- **Primary Groq search with strict error-only OFY fallback:** `OfyFallbackProvider` triggers only on genuine provider/quota failures (never on valid empty results), preserving honest discovery provenance (`DiscoveryStatus`). *Trade-off:* live search remains coupled to Groq `browser_search` availability and upstream error behavior.

---

## Architecture and Data Flow

```mermaid
flowchart TD
    Browser["Browser (React 19 SPA + sessionStorage recovery)"] -->|"/api/* (Vite :8443 proxy in dev)"| FastAPI["FastAPI App (uvicorn --workers 1)"]

    FastAPI --> Guards["Limits, Slots, SearchBudget, GroqCallBudget"]
    FastAPI --> Store["In-Memory SessionStore (1h rolling TTL, max 500 sessions, leases)"]

    FastAPI --> Analyzer["ProfileAnalyzer (Profile Extraction + Objective Validation)"]
    FastAPI --> Discovery["DiscoveryService (QueryGenerator + Top-5 Selection)"]
    FastAPI --> Verifier["VerificationService (EvidenceExtractor)"]
    FastAPI --> Matcher["Deterministic Scoring, Ranking, Report & ActionPlan"]
    FastAPI --> Advisor["AdvisorService (Context Compaction + Output Guard)"]

    Analyzer --> GroqChat["Groq Chat Completions (LLM_CHAIN)"]
    Verifier --> GroqChat
    Advisor --> GroqChat

    Discovery --> GroqSearch["GroqSearchProvider (browser_search)"]
    Discovery --> OFY["OfyFallbackProvider (curated HTML fallback)"]

    Verifier --> SafeHTTP["SafeHttpFetcher (safe_http.py SSRF guard)"]
    OFY --> SafeHTTP
    SafeHTTP --> Web["Public Official & Curated Pages (HTML only)"]
```

### End-to-End Data Flow

1. **Intake (`ProfileInput`) -> Profile Analysis (`ProfileAnalysis`):** Validates text inputs, extracts objectives, preserves long-term `career_goals` (`horizon='later'`), increments `generation`, and clears stale downstream results.
2. **Discovery (`SearchIntent` -> `OpportunityCandidate[]`):** Generates up to `4` query themes, runs primary `browser_search` (or OFY fallback on error/quota), excludes incompatible opportunity types, and picks up to `5` URL candidates (`selected_ids`) deterministically.
3. **Verification (`VerifiedOpportunity[]`):** Fetches each selected candidate once via `SafeHttpFetcher`, extracts HTML text (`<= 12,000` prompt characters), and pulls verbatim evidence snippets (`EvidenceItem`) with qualifiers.
4. **Matching, Reporting & Planning (`OpportunityMatch[]` -> `OpportunityReport` + `StrategicActionPlan`):** Computes deterministic compatibility/confidence scores, eligibility statuses, recommendation labels, and 30-day / 3–6 month plans.
5. **Grounded Advisor (`AdvisorResponse`):** Builds a compacted session snapshot without mutating shared service state across concurrent requests, queries Groq, and scrubs unverified targets through the deterministic guard.

### Core Modules

- `backend/app/main.py` — Application wiring, startup budget configuration, admission checks, and HTTP handlers.
- `backend/app/sessions.py` — In-memory `SessionStore`, operation leases (`409 operation_in_progress`), generation tracking, and `last_good` snapshot recovery.
- `backend/app/limits.py` — Rolling-window IP/session `Limiter`, FIFO concurrency `Slots`, 24-hour `SearchBudget`, and process-lifetime `GroqCallBudget`.
- `backend/app/net/safe_http.py` — DNS-pinned, non-redirect-bypassable SSRF HTTP fetcher.
- `frontend/src/` — Route handling (`App.tsx`), landing exploration (`LandingPage.tsx`), API clients (`api/`), validation (`forms/`), state recovery (`session/`), and UI screens (`screens/`).

---

## Privacy, Data Handling, and Security

- **Stored in server memory:** Active session records (profile inputs, extracted objectives, candidates, evidence, report, action plan, and up to `10` advisor messages), rolling-window IP/session timestamps, concurrency slots, and budget counters. Deleted via `DELETE /api/session/{session_id}`, `SESSION_TTL_SECONDS` (`3,600 s`) inactivity, or server restart.
- **Stored in browser storage:** Form drafts and cached results in `sessionStorage` to support browser reloads and recovery across server expiry/restart.
- **Sent externally:** Profile analysis prompts, discovery queries, extracted page snippets, and advisor prompts are sent to Groq (`api.groq.com`); verification and OFY fallback connect outbound over HTTP(S) to public pages. Avoid entering sensitive personal identifiers or secrets.
- **Security controls:** Strict scheme/port checks, `dnspython`-verified public IP pinning before socket connection (`safe_http.py`), rolling-window admission limits, `500`-session cap, `TRUSTED_PROXY_HOPS` enforcement, standardized error JSON without raw tracebacks, and deterministic advisor output filtering.
- **What Beyond does not guarantee:**
  - **Durability across restarts:** Any server restart drops all active sessions and resets counters/budgets in RAM.
  - **Linux DNS validation (`S5-2`):** Windows tests pass, while the Linux-environment DNS smoke test remains pending.
  - **Non-HTML verification:** PDF, DOCX, and JavaScript-rendered portals are unsupported.
  - **Exhaustive advisor guard filtering:** Ambiguous single-phrase mentions documented in [docs/RELEASE_READINESS.md](docs/RELEASE_READINESS.md) remain residual text risks.
  - **External security audit & dev host binding:** No external security audit has been completed, and Vite's dev config defaults host binding to `0.0.0.0` unless overridden with `FIGMA_DEV_SERVER_HOST=127.0.0.1`.

---

## Project History and Maintainer

Git history on `https://github.com/TaniaW777/Beyond.git` shows development by a single contributor (`TaniaW777` / ZABRE Tania across 203 commits through PR `#24`), progressing from the initial pipeline and SSRF/rate-limit hardening through data-quality diagnostics (`DQ1`–`DQ9`) and Milestone M5.

---

## Repository Structure

```text
beyond/
├── .env.example              # Backend environment template (copy to .env)
├── LICENSE                   # MIT License (Beyond original source code; exclusions in THIRD_PARTY_NOTICES.md)
├── PROGRESS.md               # Historical phase-by-phase build log
├── README.md
├── THIRD_PARTY_NOTICES.md    # Licensing scope, precautionary icon notices, fonts, AI imagery, and services
├── backend/
│   ├── constraints.txt       # Tested Python dependency pins (incl. dnspython==2.9.2)
│   ├── pytest.ini            # Pytest config (testpaths = tests)
│   ├── requirements.txt      # Core runtime dependencies (see dnspython note below)
│   ├── requirements-dev.txt  # Dev/test dependencies (-r requirements.txt -c constraints.txt + pytest)
│   ├── app/                  # FastAPI entrypoint, config, limits, sessions, net, and pipeline packages
│   ├── tests/                # 45 offline test_*.py suites + fixtures + fakes
│   └── tools/dq9_report.py   # Three-objective session diagnostic CLI
├── docs/                     # Architecture, roadmap, status, release checklist, logs, investigations, screenshots/
├── frontend/
│   ├── .mise.toml            # Node 22 / pnpm 10.34.3 version pins
│   ├── package.json          # Vite, Vitest, TypeScript, oxfmt scripts
│   ├── vite.config.ts        # Dev server (:8443) and /api proxy to 127.0.0.1:8000
│   ├── public/               # Favicon, static UI SVG/PNG assets, and self-hosted Inter/Lora WOFF2 fonts
│   └── src/                  # React routes, landing filters, API client, forms, session provider, screens & tests
└── phase0.5/, phase2a/–phase2g/, phase_audit/, phase_fallback/
                              # Historical development artifacts (outside runtime app)
```

> **Important warning:** Do not run `pytest` from the repository root (`beyond/`). Historical scripts under `phase*` (such as `phase2a/integration_test.py`) can execute live Groq API calls when discovered from the root directory. Always run backend tests from inside `backend/`.

---

## Getting Started

### Prerequisites

- **Python:** Tested and pinned on Python `3.13` (`backend/constraints.txt`; verified locally on `3.13.3`)
- **Node.js and pnpm:** Node `22+` and `pnpm` `10+` (`frontend/.mise.toml` pins `node = "22"` and `pnpm = "10.34.3"`; verified locally on Node `v24.11.0`, `pnpm` `10.29.2`)
- **Groq API Key:** Required for live LLM analysis, `browser_search`, claim extraction, and advisor chat (not required for offline test suites or browsing `/` and `/guide`)

### 1. Clone and Create `.env`

<details open>
<summary><strong>Linux / macOS (Bash)</strong></summary>

```bash
git clone https://github.com/TaniaW777/Beyond.git
cd Beyond
cp .env.example .env
# Edit .env and set GROQ_API_KEY=<your-groq-api-key>
```

</details>

<details>
<summary><strong>Windows (PowerShell)</strong></summary>

```powershell
git clone https://github.com/TaniaW777/Beyond.git
cd Beyond
Copy-Item .env.example .env
# Edit .env and set GROQ_API_KEY=<your-groq-api-key>
```

</details>

### 2. Backend Setup

<details open>
<summary><strong>Linux / macOS (Bash)</strong></summary>

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

For production without `pytest`:

```bash
pip install -r requirements.txt -c constraints.txt
```

</details>

<details>
<summary><strong>Windows (PowerShell)</strong></summary>

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

For production without `pytest`:

```powershell
pip install -r requirements.txt -c constraints.txt
```

</details>

> **Known `dnspython` packaging discrepancy (`origin/main`):** `backend/app/net/safe_http.py` imports `dns.*` (`dnspython`) at runtime, yet the published `backend/requirements.txt` on `main` (`fastapi`, `uvicorn`, `pydantic`, `httpx`, `pytest`, `python-dotenv`) currently omits `dnspython` while [backend/constraints.txt](backend/constraints.txt) pins `dnspython==2.9.2`. Adding `dnspython` to the published manifest remains an open repository packaging fix (a pinned local modification to `backend/requirements.txt` exists separately outside committed history). Until `backend/requirements.txt` is updated upstream, clean installs from `main` also require `dnspython==2.9.2` (`pip install dnspython==2.9.2`) as a temporary environment step.

### 3. Frontend Setup

From the repository root:

```bash
cd frontend
pnpm install --frozen-lockfile
```

### 4. Run Locally

Start the backend and frontend in two separate terminals.

**Terminal 1 — Backend (`--workers 1` required; do not use `--reload`):**

From the repository root:

- **Linux / macOS (Bash):**

  ```bash
  ./backend/.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1
  ```

- **Windows (PowerShell):**

  ```powershell
  .\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1
  ```

Why process topology matters:
- **Multiple workers (`--workers > 1`):** Each worker runs its own isolated `SessionStore`, `Limiter`, `Slots`, `SearchBudget`, and `GroqCallBudget`, splitting user sessions across processes and multiplying rate limits and budgets by the worker count.
- **Auto-reloader (`--reload`):** Spawns a parent watcher and restarts the worker process on file edits, wiping active sessions and resetting counters/budgets mid-session. Use `--workers 1` without `--reload`.
- **Process restarts:** Any backend restart clears all in-memory sessions and resets admission counters and token/call budgets.

Verify the backend is up:
- Health check: `http://127.0.0.1:8000/health` (returns `{"status":"ok","phase":"1-foundation"}`)
- Interactive OpenAPI docs (available when Uvicorn is running): `http://127.0.0.1:8000/docs` and `http://127.0.0.1:8000/redoc`

> Opening `http://127.0.0.1:8000/` in a browser returns a JSON `404` (`not_found`) envelope because Uvicorn serves only API and OpenAPI routes—always open the frontend URL below.

**Terminal 2 — Frontend (Vite dev server on `:8443`):**

- **Linux / macOS (Bash):**

  ```bash
  cd frontend
  FIGMA_DEV_SERVER_HOST=127.0.0.1 pnpm dev
  ```

- **Windows (PowerShell):**

  ```powershell
  cd frontend
  $env:FIGMA_DEV_SERVER_HOST = "127.0.0.1"
  pnpm dev
  ```

Open **`http://127.0.0.1:8443/`** (or `http://localhost:8443/`). Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000` (`BEYOND_API_TARGET`, `changeOrigin: false`), keeping development requests same-origin without extra CORS setup. Setting `FIGMA_DEV_SERVER_HOST=127.0.0.1` avoids exposing the dev proxy on `0.0.0.0`.

### Production and Reverse-Proxy Notes

When serving a built `frontend/dist` bundle (`pnpm build`) behind a reverse proxy in front of single-worker Uvicorn:

- Keep `--workers 1`.
- Set `TRUSTED_PROXY_HOPS` to match your proxy count so per-IP admission reads the client's `X-Forwarded-For` IP rather than the proxy IP.
- If setting an upstream proxy read timeout to match the frontend's `1,020 s` (`1,020,000 ms`) discovery timeout ceiling, note that this is only an **upper-bound abort threshold** (preventing premature gateway `504` errors while the frontend is still waiting)—it is **not** a guaranteed execution duration, and upstream Groq socket deadlines (`180 s` chat / `240 s` search) or provider errors still abort or finish earlier.

---

## Environment Variables and Configuration

### Backend Variables

Loaded from process environment or root `.env` via `python-dotenv` (`backend/app/config.py`):

| Variable | Required | Default (`config.py` / `main.py`) | Validation & Behavior |
|---|---|---|---|
| `GROQ_API_KEY` | Yes | `""` | Stripped at load; `Settings.validate()` raises `ConfigError` at startup if empty |
| `LLM_CHAIN` | No | `groq:openai/gpt-oss-120b,groq:openai/gpt-oss-20b,groq:qwen/qwen3.8-27b` | Comma-separated `provider:model` entries; unknown or unwired providers fail fast at startup (`build_chain_from_config`) |
| `DISCOVERY_TOKEN_BUDGET` | No | `200000` | Must be `> 0`; `load_settings()` parses `int(...)` before `validate()` |
| `SESSION_TTL_SECONDS` | No | `3600` | Must be `> 0`; `load_settings()` parses `int(...)` before `validate()` |
| `CORS_ORIGINS` | No | `[]` (`main.py` falls back to `http://localhost:5173,http://127.0.0.1:5173`) | Comma-separated allowed origins when calling FastAPI cross-origin (not needed when proxied via Vite `/api`) |
| `TRUSTED_PROXY_HOPS` | No | `0` | Whole integer `>= 0` (invalid strings/negatives raise `ConfigError`); `0` uses peer TCP IP |
| `GROQ_CALL_BUDGET` | No | `None` (unset/blank = tracking-only) | Optional whole integer `>= 0` capping total outgoing Groq HTTP calls for the process lifetime (omitted from `.env.example`) |

### Frontend Variables

Read by `frontend/vite.config.ts` and `frontend/src/api/client.ts`:

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `8443` | Vite dev server and preview port (`strictPort: true`) |
| `FIGMA_DEV_SERVER_HOST` | `0.0.0.0` | Vite bind interface (`127.0.0.1` recommended locally) |
| `BEYOND_API_TARGET` | `http://127.0.0.1:8000` | Target backend URL for Vite's `/api` dev proxy |
| `VITE_API_BASE_URL` | `""` | Base URL for API calls (empty string targets same-origin `/api`) |
| `FIGMA_PUBLIC_URL` | `""` | Optional public base path for built assets |

---

## Troubleshooting

| Symptom | Cause | Resolution |
|---|---|---|
| `ModuleNotFoundError: No module named 'dns'` | `backend/requirements.txt` on `main` omits `dnspython` needed by `safe_http.py` | Install `dnspython==2.9.2` inside `backend/.venv` until the published manifest is updated. |
| `RuntimeError: Configuration invalid: GROQ_API_KEY is not set...` | Missing `.env` or empty `GROQ_API_KEY` | Copy `.env.example` to `.env` in root and set a valid `GROQ_API_KEY`. |
| Opening `http://127.0.0.1:8000/` shows `{"error":{"code":"not_found",...}}` | Port `8000` hosts only the JSON backend API | Open **`http://127.0.0.1:8443/`** for the web interface, or `http://127.0.0.1:8000/docs` for Swagger UI. |
| CORS errors or wrong API target | Frontend served cross-origin without Vite `/api` proxy | Run via Vite `:8443` `/api` proxy, or include your frontend origin in `CORS_ORIGINS`. |
| `/api/discover` aborts early or reverse proxy returns `504` | Proxy read timeout lower than `TIMEOUTS_MS.discover` (`1,020,000 ms`) | Check backend discovery logs; in proxied deployments allow upstream read timeouts matching the configured ceiling. |
| LLM calls fail with `QuotaExhaustedError` / budget limit | Process-lifetime `GROQ_CALL_BUDGET` cap reached | Unset or raise `GROQ_CALL_BUDGET` and restart the single-worker Uvicorn process. |
| Browser reports expired/lost session | Process restarted, `--reload` triggered, idle `1 h` TTL elapsed, or `500`-session cap reached | Use `/recover` to restore cached client results (`POST /api/session/{id}/restore-results`) or re-run analysis with preserved inputs. |

---

## API Overview

Beyond defines **17 application routes** (`GET /health` plus 16 `/api/*` endpoints), alongside **4 FastAPI auto-generated OpenAPI/documentation routes** (`/docs`, `/docs/oauth2-redirect`, `/redoc`, `/openapi.json`) for 21 total registered FastAPI routes (`backend/app/main.py`).

### Application Endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Health check (`{"status":"ok","phase":"1-foundation"}`; exempt from general per-IP rate limit) |
| `GET` | `/api/status` | Safe runtime snapshot (`llm_chain`, `discovery`, `active_sessions`, `verification`, `rate_limits`) |
| `POST` | `/api/session` | Create a new in-memory session (`201`) |
| `GET` | `/api/session/{session_id}` | Fetch current session summary, generation, TTL remaining, and stage flags |
| `POST` | `/api/session/{session_id}/restore-results` | Restore client-cached results into a fresh session (`R4` recovery) |
| `DELETE` | `/api/session/{session_id}` | Delete session state immediately |
| `POST` | `/api/profile` | Submit 4 profile inputs and run `ProfileAnalyzer` (creates a session if `session_id` is omitted) |
| `GET` | `/api/session/{session_id}/analysis` | Retrieve current `ProfileAnalysis` |
| `POST` | `/api/discover` | Run targeted discovery (`GroqSearchProvider` / `OfyFallbackProvider`) and top-5 selection |
| `POST` | `/api/verify` | Verify selected candidate URL(s) via `SafeHttpFetcher` and extract evidence |
| `POST` | `/api/match` | Score and rank verified opportunities deterministically (`MatchingService`) |
| `POST` | `/api/report` | Build `OpportunityReport` from matches and verified opportunities |
| `GET` | `/api/session/{session_id}/report` | Retrieve stored `OpportunityReport` |
| `POST` | `/api/action-plan` | Generate `StrategicActionPlan` (`30-day` and `3–6 month` steps) |
| `GET` | `/api/session/{session_id}/action-plan` | Retrieve stored `StrategicActionPlan` |
| `POST` | `/api/advisor/chat` | Send a question to `AdvisorService` |
| `GET` | `/api/session/{session_id}/advisor/history` | Retrieve bounded session chat history (last `10` messages) |

### Error Envelope & Configured Client Timeouts

All API and validation errors (`backend/app/errors.py`) return a single JSON format (with `Retry-After` headers where backoff applies):

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "retryable": false,
    "detail": {}
  }
}
```

Frontend fetch abort ceilings (`frontend/src/api/endpoints.ts`):
- `profile`: `195,000 ms` (`180 s` Groq socket timeout + `15 s` margin)
- `chat`: `195,000 ms`
- `discover`: `1,020,000 ms` (upper bound spanning up to `4` discovery queries at `240 s` socket timeout + margin)
- `verify`: `120,000 ms`
- `default` (all other endpoints): `15,000 ms`

### Rate Limits, Concurrency Slots & Budgets

Enforced in process memory (`backend/app/limits.py`) over a rolling `3,600 s` (`1 h`) window:

- **Per-IP limits (`10,000` active IP capacity):** `general`: `600/hr` (every route except `GET /health`), `session_create`: `10/hr`, `profile`: `20/hr`, `discover`: `4/hr`, `verify`: `60/hr`, `advisor`: `60/hr`.
- **Per-session limits (`2,000` active session capacity):** `profile`: `6/hr`, `discover`: `2/hr`, `match`: `30/hr`, `report`: `30/hr`, `action_plan`: `30/hr`, `advisor`: `30/hr`.
- **Active sessions:** Maximum `500` concurrent sessions (`SESSION_TTL_SECONDS = 3600`).
- **FIFO concurrency slots:** `search`: `1` (`10 s` wait), `llm`: `3` (`10 s` wait), `verify`: `2` (`2 s` wait).
- **Budgets:** Rolling 24-hour `SearchBudget` (`DISCOVERY_TOKEN_BUDGET = 200,000`) plus optional process-lifetime `GROQ_CALL_BUDGET` (`GroqCallBudget` atomic pre-request slot reservation before every outgoing Groq HTTP call).

---

## Testing, Diagnostics, and CI

All automated test suites run **strictly offline** using deterministic fakes, in-memory mocks, and loopback test HTTP servers (zero live Groq calls).

| Suite / Tool | Command | What It Checks |
|---|---|---|
| **Backend pytest** | `cd backend && pytest -q -p no:cacheprovider` *(Windows venv: `..\backend\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider`)* | 45 `test_*.py` suites covering `S1` SSRF guards, `S2` rolling limiter/slots/budgets, `GroqCallBudget` concurrency, session leases/`R1`/`R4` recovery, objective extraction, OFY fallback parsing, weighted scoring (`TOTAL_WEIGHT = 105`), advisor guard/compaction, and simulated `DQ9` journeys |
| **Frontend Vitest** | `cd frontend && pnpm test` | 13 test files covering API timeouts/contracts, profile form validation, `SessionProvider` pipeline/rerun recovery, routes `/start`–`/recover`, sticky `/guide` TOC/End-session, `/mission` deferred panel, and landing filters |
| **TypeScript check** | `cd frontend && pnpm exec tsc --noEmit` | Strict TypeScript compilation across `src/` |
| **Frontend build** | `cd frontend && pnpm build` | Production Vite build (`frontend/dist/` — gitignored) |
| **DQ9 session report CLI** | `python -m backend.tools.dq9_report <session_id>` | Diagnostic check for three-objective session quality, priority labels, and evidence citations |

### CI Status

No `.github/workflows/` CI workflow is currently configured in this repository. All test, type-check, and build verification runs are executed locally.

### Latest Verified Local Results

Observed directly on `docs/readme-refresh` (offline mocks/loopback servers only; zero live Groq requests):

- **Backend `pytest`:** **`1,043 passed, 0 failed, 0 skipped`** (`3` Starlette/FastAPI deprecation warnings)
- **Frontend `pnpm test` (`vitest run`):** **`13` test files passed, `241 passed, 0 failed`**
- **Frontend `pnpm exec tsc --noEmit`:** **exit code `0`**
- **Frontend `pnpm build`:** **exit code `0`** (`47` modules transformed; emits Vite's `>500 kB` chunk-size advisory at `581.82 kB` JS / `116.74 kB` gzip)

---

## Known Limitations and Release Gates

| Area | Status | Details |
|---|---|---|
| Offline backend & frontend tests | Verified | `1,043` backend tests (`pytest`), `241` frontend tests (`vitest`), `tsc --noEmit`, and `pnpm build` pass locally offline |
| Landing-page exploration filters | Verified | Interactive dropdown controls, keyboard navigation, and card filtering verified in browser and Vitest |
| Live Groq validation (`DQ9`) | Partial (not fully passed) | **Journey 1** (funded ML/AI Master's) completed (`4` Groq calls). **Journey 2** (multi-objective funded Master's + paid internship) reached `22/30` cumulative calls and encountered an unresolved live internship `browser_search` HTTP `400` (`type="unknown"`, `code="unknown"`). **Journey 3** was waived prior to M5 merge. |
| Single-worker RAM volatility | Design limit | Sessions, rate limits, slots, and budgets exist only inside one Uvicorn process (`--workers 1`); restarts wipe active sessions and reset counters |
| HTML-only verification | Design limit | `SafeHttpFetcher` / extraction checks static HTML only; PDF, DOCX, and client-rendered JS portals are not extracted |
| Linux `S1` DNS smoke test (`S5-2`) | Pending | Windows tests pass; target Linux environment check pending |
| Visual & wording sign-off (`S4-6`) | Pending | Full 12-screen gallery visual/copy review remains open (`docs/PROJECT_ROADMAP.md`) |
| Production hosting (`S5-3`–`S5-5`) | Pending | Single-worker server and reverse proxy not yet provisioned |

---

## Documentation Index

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Pipeline architecture, module boundaries, data contracts, and invariants |
| [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) | Current development stage, v1 vs. deferred scope, and verification ledger |
| [docs/PROJECT_ROADMAP.md](docs/PROJECT_ROADMAP.md) | Milestone plan (`M1`–`M6`) and remaining release blockers |
| [docs/RELEASE_READINESS.md](docs/RELEASE_READINESS.md) | Pre-release criteria, hosting checklist, and baseline evidence |
| [docs/EXECUTION_LOG.md](docs/EXECUTION_LOG.md) | Chronological implementation, bug-fix, and test log |
| [docs/EXECUTION_PLAN.md](docs/EXECUTION_PLAN.md) | Phased engineering history (`Phases 1–2G`) |
| [docs/DISCOVERY_IMPROVEMENT_PLAN.md](docs/DISCOVERY_IMPROVEMENT_PLAN.md) | Data-quality improvement plan (`DQ1`–`DQ9`) |
| [docs/GIT_RECOVERY_PLAN.md](docs/GIT_RECOVERY_PLAN.md) | M2.5 publication recovery record |
| [docs/investigations/backend-audit.md](docs/investigations/backend-audit.md) | Backend audit findings |
| [docs/investigations/llm-chain-audit.md](docs/investigations/llm-chain-audit.md) | LLM failover investigation |
| [docs/investigations/opportunities-for-youth-fallback.md](docs/investigations/opportunities-for-youth-fallback.md) | OFY fallback evaluation |
| [docs/investigations/opportunities-for-youth-prototype.md](docs/investigations/opportunities-for-youth-prototype.md) | OFY prototype validation |
| [docs/investigations/leboursier-fallback.md](docs/investigations/leboursier-fallback.md) | Alternative curated fallback assessment |
| [PROGRESS.md](PROGRESS.md) | Phase-by-phase build log |

---

## License and Third-Party Credits

- **Application source code & MIT scope:** Beyond's original application source code (`backend/`, `frontend/src/`, excluding third-party packages) is licensed under the [MIT License](LICENSE) (`Copyright (c) 2026 Wendtoin Filomène Tania ZABRE`). Beyond's MIT License **does not** automatically cover third-party software dependencies, bundled fonts, generated UI icons, Figma Make-generated raster images, documentation screenshots reproducing generated assets, or external services. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the complete scope and asset boundaries.
- **Brand artwork (`frontend/public/favicon.svg` & brand SVGs):** Beyond's brand graphics (`165e1.svg`, `8d2bc.svg`, `968ea.svg`, `ad021.svg`, `bf387.svg`, `c3393.svg`, `d8774.svg`, `e958e.svg`, and the outer framing of `c636d.svg` and `f286d.svg`) began as the owner's hand-drawn designs and were subsequently refined in Figma using her instructions. Original human-authored expression is contributed under the [MIT License](LICENSE); purely AI-assisted modifications carry no claim of exclusive copyright ownership, and the embedded icon-like elements (`c636d.svg#Rocket`, `f286d.svg#arrow-up-right`) are excluded from Beyond's MIT claim.
- **Open-source dependencies:** Runtime and development packages across Python and Node remain governed by their respective upstream licenses (`MIT`, `BSD-3-Clause`, `ISC`, and `Apache-2.0`).
- **UI icons (`frontend/public/assets/`):** The 49 UI SVG files and the two embedded elements (`c636d.svg#Rocket`, `f286d.svg#arrow-up-right`) were exported through **Figma Make** and show strong geometric similarities to Lucide and Feather definitions, though their exact upstream package provenance is not confirmed (`frontend/package.json` has no icon-library dependency and no `.fig` source manifest exists). They are excluded from Beyond's MIT claim, and precautionary Lucide (ISC) and Feather (MIT) notices are reproduced in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- **Typography (`frontend/public/fonts/`):** Self-hosted `Inter` and `Lora` WOFF2 font families remain governed by the SIL Open Font License 1.1 ([frontend/public/fonts/Inter-OFL.txt](frontend/public/fonts/Inter-OFL.txt), [frontend/public/fonts/Lora-OFL.txt](frontend/public/fonts/Lora-OFL.txt)).
- **AI-generated raster images & screenshots:** `frontend/public/assets/8f016.png` and `frontend/public/assets/b3005.png` were generated in **Figma Make** on a personal free Starter account from the owner's original text descriptions, and carry provenance-related metadata identifying Google Generative AI (`Made with Google AI`, `trainedAlgorithmicMedia`, C2PA, and SynthID watermarking; metadata does not establish exclusive copyright ownership or guarantee non-infringement). They — along with visual captures in `docs/screenshots/landing-page.png`, `docs/screenshots/profile-intake.png`, and `docs/screenshots/profile-review.png` — are excluded from Beyond's MIT claim; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- **External AI & search services:** Groq (`api.groq.com`), Figma / Figma Make, underlying model providers, and Opportunities for Youth remain governed by their respective provider terms and are excluded from Beyond's MIT License.
