# Beyond — Execution Plan

Single source of truth for remaining work. Statuses: `NOT_STARTED`, `IN_PROGRESS`, `BLOCKED`, `COMPLETED`, `NEEDS_REVIEW`. A task is `COMPLETED` only when every item in its definition of done has been checked. "§" references are to the spec, revision 118 (see `CLAUDE.md`). See also `docs/PROJECT_STATUS.md` (current snapshot), `docs/PROJECT_ROADMAP.md` (sequential milestones), and `docs/GIT_RECOVERY_PLAN.md` (commit batches & manual Git commands).

Last verified against the repository: 2026-12-13 (branch `release/phase2b-integration` at `b4a2f77e415f4b166d87d1b5ae35bdbe9d1d55eb` after M2.5 `39`-commit/`6`-push publication; `31` uncommitted local entries for M3 + excluded `backend/requirements.txt`; backend `992 passed` after M3 edits, `tsc --noEmit` exit `0`, frontend `237 passed` across `13` files, Vite build OK; historical 2026-11-29 checks: cursor check `0` failures, `72/72` responsive pages). Open user decisions and the release checklist: `docs/RELEASE_READINESS.md`.

## 1. Product objective

A student enters five inputs (optional CV, story, field of interest, career goals, immediate priority). Beyond returns, in one browser session and with no account:

1. a Strategic Profile Analysis;
2. up to 5 verified opportunities, ranked by fit;
3. an opportunity report and a 30-day / 3–6-month action plan;
4. an advisor chat grounded in those results.

Unknowns and unverified claims stay visible. Nothing is persisted beyond the session.

## 2. Existing architecture (baseline as of S3/DQ completion — see `docs/PROJECT_STATUS.md`)

- **Backend** (`backend/app`): FastAPI 0.142, Python 3.13, single-process. Pipeline: profile (`analysis/`, LLM) → discover (`discovery/`: Groq browser search, curated fallback) → verify (`verification/`: safe fetch + LLM extraction) → match (`matching/`) → report (`reporting/`) → action plan (`planning/`) → advisor (`advisor/`, LLM), plus `GET` recovery endpoints (`R1`) and CV upload (`B2`).
  - Rolling 1 h in-memory sessions with `generation` tracking (`sessions.py`); limits, atomic admission, slots, session cap, search budget in `limits.py`; canonical error envelope in `errors.py`; safe HTTP in `net/`.
- **Frontend** (`frontend/`): React 19, Vite 8, Tailwind 4, TypeScript strict.
  - Typed API client (`src/api/`), session state/pipeline/recovery (`src/session/`), path+query routing (`App.tsx`), wired intake/review/analysis/profile/scout/detail/plan/advisor screens (`F1–F14`, `R2–R3`), interactive `#opportunities` exploration filter dropdowns (`LandingPage.tsx`), Vite `/api` proxy (`vite.config.ts`), and `237` Vitest tests (`src/**/*.test.ts*`).

| Screen | File | Route |
|---|---|---|
| 01 Start | 17175 | `/start` |
| 02 Review | 17249 | `/review` |
| 03 Analysis | 17333 | `/analysis` |
| 04 Profile | 17407 | `/profile` |
| 05 Scout | 17594 | `/opportunities` |
| 06 Detail | 17993 | `/opportunity` |
| 07 Plan | 18160 | `/action-plan` |
| 08 Weekly Mission | 18376 | `/mission` |
| 09 Advisor | 18615 | `/advisor` |
| 10 Guide | 18730 | `/guide` |
| 11 Edit | 18870 | `/edit-inputs` |
| 12 Recover | 18992 | `/recover` |

## 3. Completed work

| ID | Work | Status | Evidence |
|---|---|---|---|
| S1 | Safe HTTP / SSRF protection (§11.1) | `COMPLETED` | `net/safe_http.py`, `tests/test_safe_http.py`. Note: `backend/requirements.txt` was pinned (`S5-1` / `2026-11-29`). The Linux DNS smoke test is still open (`S5-2`). |
| S2 | Rate limits, atomic admission, slots, session cap, search budget, error envelope (§11.2), plus the discovery-status correction (shared budget vs provider quota) | `COMPLETED` | `limits.py`, `errors.py`; 104 tests across `test_errors`, `test_limits`, `test_slots`, `test_limits_api`; full suite 524 passed on 2026-11-07 |
| S3 (`B1–B8`, `F1–F14`, `R1–R3`) | Session lifecycle, rolling TTL, generations, CV extraction, typed errors, candidate selection/verify, GET recovery, wired UI, contract fixtures | `COMPLETED` | Implemented & tested with fakes/mocks (`2026-11-25` to `2026-11-29`; 21/21 S4 browser scenarios). Minor contract/UI follow-ups tracked in `docs/PROJECT_ROADMAP.md` (`M2`, `M3`, `NB3`). |
| `DQ1–DQ8` | Multi-objective analysis, dynamic query generation, snippet extraction, deduplication, structured claims, type/affordability/scoring alignment, advisor guard | `COMPLETED` (local/fake validation; `DQ9` real Groq pending) | Implemented & tested locally; M2 P0 reliability fixes (`dq9_report.py`, `advisor` concurrency/compaction/guard) and M3 P1 contract/classification/scoring/timeout alignment + interactive landing-page exploration filters `COMPLETED` 2026-12-13 (`992` backend / `237` frontend tests green). |
| Phases 0–2G | Pipeline foundation, discovery, verification, matching, report, plan, advisor | `COMPLETED` (pre-existing) | Existing backend tests |
| Screens 01–13 | Static screens registered in `App.tsx` | `COMPLETED` (design only) | Commits up to `9d8375c` |

**Note (Repository history):** `S1`, `S2`, `S3`, `DQ1–DQ8`, `S4/S5` prep, and `M2` (`160` files across `39` commits `C1–C39`) were published by the M2.5 recovery (`2026-12-13`) onto `origin/release/phase2b-integration` (`b4a2f77`), leaving `backend/requirements.txt` local-only. Subsequent **M3** work (`30` publication files: 6/6 P1 fixes + interactive landing-page filters + tracking docs) awaits user manual 3-push publication onto `release/phase2b-integration` prior to PR review to `main`.

## 4. Historical S3 audit baseline (resolved in `B1–B8`, `F1–F14`, `R1–R3`)

- **Inputs are lost.** `[Resolved in B1, B2]` Backend has `immediate_priority` and `POST /api/profile/extract-cv`.
- **Sessions:** `[Resolved in B3, B4]` Rolling 1 h expiry, `generation` counter, downstream invalidation, explicit 404 on unknown `session_id`.
- **Discovery and verification:** `[Resolved in B5, B6]` Per-generation reset and explicit candidate selection / per-candidate verify.
- **Errors:** `[Resolved in B7]` Canonical error envelope (`{"error": {code, message, retryable, retry_after_s, details}}`); empty profile returns 422.
- **Reload:** `[Resolved in R1]` Five GET endpoints (`profile`, `discover`, `report`, `plan`, `advisor`) restore state on reload.
- **Frontend:** `[Resolved in F1–F14, R2–R3]` API layer, session pipeline, URL+query routing, and dev proxy added.
- **Dev setup:** `[Resolved in B8, F1]` Backend CORS defaults include `http://localhost:8443` / `https://localhost:8443` (note: `vite.config.ts` binds `0.0.0.0:8443` unless overridden).

## 5. Phases and dependencies

```
S3 backend:   B1 → B2 → B5 → B6 → B7 → B8        (B3, B4 deferred by D2)
S3 frontend:  F1 (needs B8) → F2 → F3 … F14      (one screen per task)
S4 end-to-end validation (needs S3)
S5 deployment preparation (needs S4; S5-2 can run any time on Linux)
```

Backend first, because every frontend binding depends on the corrected contracts (audit §8). This follows spec §12.

## 6. Tasks

### Decisions (resolved by the user, 2026-11-07)

| ID | Decision | Effect on the plan |
|---|---|---|
| D1 | Backend first: B1–B8, then F1–F14 | Order as in section 5 |
| D2 | **CV upload deferred** from the first functional release; no CV dependencies | B3, B4 deferred; F3/F12 hide the upload box (no `pypdf`, no `defusedxml`) |
| D3 | Unsupported features stay honestly unavailable or hidden, in the approved visual language | Spec §10 hide/correct rules apply to F7–F14 |
| D4 | Vite development proxy | F1 adds `server.proxy`; CORS unchanged |
| D5 | Same-origin production behind a reverse proxy; deployment-specific settings stay open until the host is confirmed | S5-3/S5-4 wait for the hosting details |
| D6 | Keep the S2 rate limits | No limit changes |
| D7 | Clean up sessions created when the initial profile processing fails | Done in B1 (`submit_profile`) |
| O1 wording | The CV-free disclosure is approved for reuse on Screens 02, 11 and 12, subject to accuracy against Groq's applicable privacy and retention terms (checked at S5-5) | `src/copy.ts` |
| Guide examples | Keep the Guide's Maya examples and the "Illustrative session" badge, clearly identified as illustrative | Screen 10 unchanged |
| D8 | Lightweight browser-based testing where appropriate | S4-1 may add one small browser test tool, chosen at S4 and approved as a dependency then |

### S3 — Backend contract completion

**B1 — Profile contract (§4).** `COMPLETED` (2026-11-07). Depends on S2.
- Scope:
  - add `ProfileInput.immediate_priority` (10–500 characters, at least 2 words containing letters);
  - normalize strings and apply the caps;
  - server minimum rule: an empty profile returns 422 `empty_profile` instead of 503;
  - add the prompt rule;
  - copy the priority onto `ProfileAnalysis.immediate_priority`;
  - `SearchIntent.primary_goal` uses the priority.
- Files: `schemas.py`, `analysis/profile_analyzer.py`, `main.py` (`submit_profile`), new `tests/test_profile_contract.py`, additions to `test_profile_analyzer.py`.
- Done when (checked against spec rev 118 §4.1–4.3 and §12.1 B1):
  - a sent priority is in the prompt, is copied onto `analysis.immediate_priority` from the request (never from the model), and becomes `SearchIntent.primary_goal`;
  - an invalid priority (under 10 characters, fewer than 2 words, over 500) gets 422;
  - an empty profile gets 422 `empty_profile` in the `{"error"}` envelope, before any session is created or limit consumed (other validation 422s keep FastAPI's `{"detail": [...]}` until B7);
  - normalization (strip, control characters, newline collapse, empty → None/[]) and caps (story 6,000; other strings 2,000; lists 20 × 500; career-goal items 2,000) are tested;
  - D7: a session created by a failed first submission is deleted;
  - full suite green, all prior test IDs present; the one changed assertion (empty profile 503 → 422, required by the spec) is logged.

**B2 — Session lifecycle (§6).** `COMPLETED` (2026-11-07). Depends on B1.
- Scope:
  - rolling expiry;
  - `lease()` with `op_running` (409 `operation_in_progress`);
  - generations: commit-time checks, 409 `stale_generation` and `session_ended`;
  - clear downstream results only after a successful profile;
  - an unknown ID gets 404 `session_not_found` on `/api/profile`;
  - accept `generation` on later endpoints;
  - add `GET /api/session/{id}`;
  - move S2's per-session checks and slot acquisition inside the lease;
  - one advisor message at a time;
  - D7 cleanup.
- Files: `sessions.py`, `main.py`, new `tests/test_session_lifecycle.py`.
- Done when:
  - every §6.1–6.2 rule has a test, including: expiry that rolls; no expiry while leased; each 409; old results kept after a failed regeneration and cleared after a successful one;
  - all S2 tests still pass unchanged.

**B3 — CV upload and preview (§5.1–5.4).** Deferred (D2). Depends on B2.
- Scope:
  - `PUT`, `GET` and `DELETE /api/session/{id}/cv`;
  - signature checks, in-memory extraction, contact-detail removal, preview;
  - CV limits (5 per hour per session, 20 per hour per IP) and a `cv` slot (2).
- New dependencies, approved in the spec but pending D2: `pypdf`, `defusedxml`, with pinned versions.
- Done when: every §5.3 error code is reproduced by a test, nothing is written to disk, and the CV text is never returned or logged.

**B4 — CV in analysis (§5.5).** Deferred (D2). Depends on B3.
- Done when:
  - the fenced CV block reaches the mocked LLM;
  - injected markers are stripped;
  - `cv_used` is correct;
  - the CV is never in the advisor context.

**B5 — Candidate selection (§7.1–7.3).** `COMPLETED` (2026-11-07). Depends on B2.
- Scope:
  - starting discovery bumps the generation and clears later results;
  - `select_for_verification` (k ≤ 5, at most 2 per host, no-URL candidates left out);
  - return `selected_ids` and `unchecked_without_url`;
  - add the missing S2 fields to the early `no_candidates` response.
- Files: new `discovery/selection.py`; `main.py`; new `tests/test_selection.py`.
- Done when:
  - the order is deterministic and each tie-break is tested;
  - a refresh invalidates old IDs;
  - every discovery response has the same field set.

**B6 — Verification merge and retry (§7.4).** `COMPLETED` (2026-11-07). Depends on B5.
- Scope:
  - one candidate per request;
  - 400 `not_selected`;
  - cached results;
  - `extract_detailed` separates temporary from permanent failures;
  - `verification_failures` with a 3-attempt cap;
  - merge results by ID;
  - a cap of 15 verify requests per generation;
  - `LLMBusyError` during extraction counts as a temporary failure.
- Files: `main.py`, `verification/pipeline.py`, `verification/extract.py`, new `tests/test_verify_merge.py`.
- Done when:
  - match and report never contain temporary failures;
  - the S2 atomicity tests still pass (adjusted only where B6 changes per-request semantics, with each change justified in the log).

**B7 — Common error format (§8.1).** `COMPLETED` (2026-11-07). Depends on B6.
- Scope: convert every `HTTPException` and validation error to the `{"error"}` shape, using the codes table; `POST /api/session` returns 201 (spec §8.2; kept at 200 through B2 to avoid churning existing assertions).
- Done when: `tests/test_error_envelope.py` has one test per code. Existing assertions change only where they compared the old detail string.

**B8 — Retrieval endpoints (§8.2).** `COMPLETED` (2026-11-07). Depends on B7.
- Scope: `GET /api/session/{id}/report`, `/action-plan` and `/advisor/history`.
- Done when: `tests/test_retrieval.py` shows a reload can restore everything using only GETs.

### S3 — Frontend integration

Every F task: the design is unchanged apart from the spec §10 allowances; `tsc`, `build` and `pnpm test` are green; the result is `NEEDS_REVIEW` for a visual check by the user before `COMPLETED`.

**F1 — Test tooling, API layer, proxy (§9.1).** `COMPLETED` (2026-11-07; no visual change, so no visual review needed). Depends on B8 and D4.
- Scope:
  - dev dependencies `vitest`, `@testing-library/react`, `@testing-library/user-event`, `jsdom` (approved in the spec);
  - `src/api/client.ts`, `types.ts`, `endpoints.ts`;
  - a Vite proxy from `/api` to `127.0.0.1:8000`.
- Done when:
  - `client.test.ts` covers the error envelope, timeouts, network errors and `Retry-After`;
  - `/api/status` is reachable through the proxy in dev.

**F2 — Session state, pipeline, router (§9.2–9.4).** `COMPLETED` (2026-11-07; screens render identical HTML, so no visual review needed). Depends on F1.
- Scope:
  - reducer and context;
  - `sessionStorage` key `beyond.v1`;
  - `pipeline.ts`;
  - `validateDraft` and `toProfileInput`;
  - router keeps the query string and passes `onNavigate` to every screen;
  - converted controls stop the click-text matcher.
- Done when: unit tests cover every §4.4 validation row, a failure at each pipeline stage, the 409 reload and the 404 reset. The screens are visually unchanged.

The screen tasks below each bind one screen as its row in spec §10 describes, and are tested as listed.

| Task | Screen | Depends on | Status | Tested by |
|---|---|---|---|---|
| F3 | 01 Start | F2 | `COMPLETED` (visual review approved by the user, 2026-11-07) | typing, validation messages; upload box shown as unavailable (D2) |
| F4 | 02 Review | F3 | `NEEDS_REVIEW` (functional criteria met 2026-11-07; awaiting visual review) | read-only render; Edit goes to `/start`; Begin starts the pipeline |
| F5 | 03 Analysis | F4 | `NEEDS_REVIEW` | each stage status; stage 5 is never complete |
| F6 | 12 Recover | F5 | `NEEDS_REVIEW` | a 503 lands on Recover; each button; the draft is kept |
| F7 | 04 Profile | F5 | `NEEDS_REVIEW` | fixture `ProfileAnalysis`; hidden sections; empty lists; Inferred Potential shows only `basis == inference` (§10.1) |
| F8 | 05 Scout | F5, B6 | `NEEDS_REVIEW` | 0, 3 and 5 entries; failures; every §7.6 status, including `search_busy`; the sort toggle |
| F9 | 06 Detail | F8 | `NEEDS_REVIEW` | lookup by `id` and `g`; the stale state; the source link; shortlist |
| F10 | 07 Plan | F5 | `NEEDS_REVIEW` | fixture plan; 2 timeline groups; metric horizons |
| F11 | 09 Advisor | F10 | `NEEDS_REVIEW` | send; suggested questions; busy and 503 keep the draft; disabled before a plan exists |
| F12 | 11 Edit | F3, F5 | `NEEDS_REVIEW` | change marking; priority comparison; Cancel; Regenerate; CV warning |
| F13 | 10 Guide + End session on every screen | F2 | `COMPLETED` (visual review approved by the user, 2026-11-07) | DELETE called (a 404 counts as success); state cleared; navigation to `/` |
| F14 | 08 Weekly Mission "not available" panel | F2 | `COMPLETED` (visual review approved by the user, 2026-11-07) | the panel renders; no sample content remains |

### UAT remediation (real-browser UAT, 2026-11-08)

The UAT found that the backend pipeline works, but no screen after Review showed the user's results; progress, failures and session loss were invisible; and text-based navigation misrouted many controls. The UAT report labels "B6" and "B7" map to R2 and R1 here (the plan's B6/B7 are the completed backend tasks).

| ID | Task | Depends on | Status | Done when |
|---|---|---|---|---|
| R1 | Rerun keeps the last successful results (user decision, 2026-11-08): warn and confirm before rerunning; the previous report and plan stay until a new run succeeds; a failed, rate-limited or interrupted rerun restores them | B8 | `COMPLETED` | Backend: a snapshot of the last complete result set, survived by new generations; a restore endpoint; tests. Frontend: confirmation, results kept on screen during a rerun, restored after a failure; tests and a real-browser check |
| R2 | Survive an interrupted analysis (UAT B6): the session ID is known before the long request; after a reload the frontend can tell whether work is running, done or failed, and resumes or offers recovery; no inaccessible sessions | B8 | `COMPLETED` | The session is created first and stored; a reload during each stage resumes or reports honestly; real-browser reload test |
| R3 | Replace text-based navigation: explicit links on tabs and controls; no navigation from arbitrary text | F2 | `COMPLETED` | `clickRoutes` removed; every UAT misroute fixed; keyboard reachable |
| R4 | Session-lost message (§6.4) on every relevant screen | F2 | `NEEDS_REVIEW` | After a 404 the message shows on the screen in use; drafts kept |

### Discovery quality (`DQ1–DQ8` implemented; `DQ9` real Groq validation pending authorization)

From the read-only discovery audit of 2026-11-08 (D1–D9). Design, file lists, tests, risks and the decisions Q1–Q12 are in `docs/DISCOVERY_IMPROVEMENT_PLAN.md`. Interface frozen; discovery statuses, the 4-query cap, the 5-candidate cap and S1/S2 unchanged; API changes additive. `DQ1–DQ8` were implemented (`Q1–Q3`, `Q5–Q7`, `Q9–Q13` settled in code; `Q4` decided 2026-11-08; `Q8` live Groq latency vs `8` target queries remains open), and simulated `DQ9` passed locally (`8/8` scenarios). Milestone M2 P0 fixes and Milestone M3 P1 contract/classification/scoring/timeout fixes (`6/6` issues) completed `2026-12-13` prior to real Groq `DQ9` (`M5`).

| ID | Task | Depends on | Status | Done when |
|---|---|---|---|---|
| DQ1 | Objectives detected from all four fields (structured, validated against the user's words, no invented priority) | approval | `COMPLETED` | Multi-objective, hallucination, aspiration, duplicate and ambiguity tests pass; contract fixtures regenerated |
| DQ2 | Objective-aware queries; no `None`; type-aware fallback query | DQ1 | `COMPLETED` | Job/internship requests produce no scholarship-only queries; every objective searched within the 4-query cap |
| DQ3 | Provider error categories, bounded 429 and 5xx retry, `skipped_rate_limited`, auth stop, per-query safe instrumentation | DQ2 | `COMPLETED` | 5xx retried once (2 s, run-budget-bounded); 429 behavior and S2 slot/budget unchanged; 401/403 stops the run; remaining queries recorded as skipped; one safe INFO line per query; retry fields and persisted statuses tested |
| DQ4 | Candidate extraction (JSON first, robust text parser), structured fields, citations and dedupe merge | DQ2 | `COMPLETED` | Prompt requests approved fields; optional candidate fields added; citation-only entries stay URL-less; dedupe unions attribution/citations and keeps first non-empty text; fixtures and 12 new extraction tests pass |
| DQ5 | Type-aware selection (§7.3 change), type/compensation claims, objective alignment, wrong-type exclusion (Q4), fit threshold (Q5), honest labels and plan | DQ1, DQ4 | `COMPLETED` | Wrong-type opportunities excluded from selection and report entries, kept with count; objective alignment dimension added; minimum fit threshold enforced; honest priority labels; application-preparation actions only for strong targets; type evidence precedence fixed; 26 unit scenarios pass |
| DQ6 | Discovery provenance kept in the session, the summary, the R1 snapshot and report entries | DQ3, DQ4 | `COMPLETED` | Status, query runs, fallback use and per-objective counts survive reload and restore |
| DQ7 | Advisor discovery context and report limitations | DQ6 | `COMPLETED` (review applied 2026-11-29) | User approved A1–A3 and W1–W2 (`RELEASE_READINESS.md` §2); applied with `tests/test_dq7_review_fixes.py` (19 tests) and journey wording checks; guard probe: general advice kept, invented opportunities, unknown links and pushed weak options still replaced. The real model's wording is still checked in the DQ9 run |
| DQ8 | Documentation corrections (D9) and honest curated fallback | DQ2 | `COMPLETED` | `ARCHITECTURE.md` and code comments match the fallback implementation; `excluded_reason: wrong_type` recorded internally; no UI field added |
| DQ9 | Regression and one real-provider validation run by the user | DQ1–DQ8 | `BLOCKED` (user authorization for Groq) | Simulated part done 2026-11-29: `tests/test_dq9_three_objective_journey.py` (9 tests) and the three-objective browser journey (8/8); suites green; protocol and read-only evidence tool `backend/tools/dq9_report.py` ready (`RELEASE_READINESS.md` §3). Real run not started |

### S4 — End-to-end validation

Run against the real backend with fake providers. No Groq.

| ID | Scope | Depends on | Status | Done when |
|---|---|---|---|---|
| S4-1 | Complete journeys: Start → Review → Analysis → Profile → Scout → Detail → Plan → Advisor → End session; and Edit → regenerate | S3 | `COMPLETED` | Real UI journey executed with fake providers (`2026-11-25` to `2026-11-29`); checklist and responses recorded in the log. Wrong-type defect found and fixed `2026-11-25` |
| S4-2 | Navigation, refresh and direct routes on every route | S4-1 | `COMPLETED` | Reload restored state via five GETs; direct `/opportunities` with no session showed the empty state, no sample content |
| S4-3 | Session expiry, deletion and server restart | S4-1 | `COMPLETED` | Real browser 2026-11-29: idle expiry (TTL 4 s) → 404, banner, drafts kept; End session in another tab then reload → banner; same-tab End session clears storage and direct routes show empty states. Server restart → 404 + banner (2026-11-25) |
| S4-4 | Error handling | S4-1 | `COMPLETED` | Real browser 2026-11-29, 14 scenarios: analysis_unavailable, rate_limited, busy, server_at_capacity, validation_error, internal_error, verification_temporarily_unavailable, retry_limit_reached, prerequisite_missing, plan 500 retried once, advisor_unavailable, message_invalid, session_not_found, session_ended (S4-5 scenario); stale_generation by pipeline unit tests and the API (2026-11-25); messages and Retry-After shown, drafts kept, no raw payloads. Codes the UI never triggers (not_selected, unknown_ids, method_not_allowed) and network/timeout are covered by backend and client unit tests |
| S4-5 | Concurrency and rate limits with the real limiter | S4-1 | `COMPLETED` | Real browser, real lease and slots, repeated 5 × (4/4) on 2026-11-29: second tab gets "This session is busy in another tab" and its reload shows the first tab's results; real search slot held → "Opportunity search is busy right now"; End session in another tab during a run → 409 session_ended → session-lost state (frontend fix the same day). Real limiter 429/503 observed 2026-11-25 |
| S4-6 | Responsive check of all screens at phone, tablet and desktop widths | S3 | `NEEDS_REVIEW` | 2026-11-29: all 66 unique captures inspected by eye; 5 layout defects fixed (report tabs, guide CTA, /start tablet, side columns, header); 72/72 automated checks OK, desktop byte-identical. Gallery and report: `C:/Users/Tania/Desktop/beyond-visual-review/` (`index.html`, `REPORT.md`). 9 routes PASS, 3 NEEDS_HUMAN_REVIEW for wording (internal field names, action-plan formatting). Waiting on the user's approval |
| S4-7 | Regression | S4-1–6 | `NEEDS_REVIEW` (waits on S4-6) | 2026-12-13 (post-M3): backend `992 passed`, `tsc --noEmit` exit 0, frontend `237 passed` (`13` files), Vite build OK, landing filters desktop & mobile (`375×812`) live browser check pass *(historical M2 snapshot `2026-12-13`: `973`/`224`; 2026-11-29: contract fixtures, S1 hashes, 21 browser scenarios, 72 responsive pages green)*; closes after user approves S4-6 |

### S5 — Deployment preparation

| ID | Scope | Depends on | Status | Done when |
|---|---|---|---|---|
| S5-1 | Environment configuration: `.env` on the server, `CORS_ORIGINS`, `VITE_API_BASE_URL` | S4 | `COMPLETED` (preparation) | Documented in `RELEASE_READINESS.md` §4.1; startup validation tested (`test_config.py`); built bundle contains no `gsk_`/`GROQ_API_KEY` (grep, 2026-11-29). Applied on the server at deployment |
| S5-2 | Linux DNS smoke test for S1 (dnspython resolver and the time limit on Linux) | none | `BLOCKED` (no Linux environment) | The S1 suite plus a resolver smoke test pass on Linux; result logged. 2026-11-29: this machine has only the `docker-desktop` WSL distribution (no Python); a Linux container would need Docker Desktop started and an image pulled (user approval), or the run happens on the deployment host |
| S5-3 | Trusted proxy configuration: set `TRUSTED_PROXY_HOPS` to match the topology | D5 | `NOT_STARTED` | Client IP verified behind the real proxy |
| S5-4 | Single-worker deployment and timeouts (`--workers 1`; proxy timeouts at least the longest request) | D5 | `NOT_STARTED` | The deployed process has one worker; a long discovery run completes through the proxy; deep links fall back to `index.html` |
| S5-5 | Production verification | S5-1–4 | `NOT_STARTED` | `/health` and `/api/status` OK; one real journey, run manually by the user (it uses Groq quota); the AI disclosure checked against Groq's current privacy and retention terms |

## 7. Testing requirements

- Backend: the full suite from `backend/`; every earlier test ID still present; new behavior covered with fakes; no Groq.
- Frontend: Vitest unit tests for the API client, reducer, validation and pipeline; one test file per bound screen using fixture responses.
- **Contract fixtures:** when F1 starts, a backend test writes sample JSON responses from `TestClient` with fakes. The frontend tests consume them, so a field that drifts on either side fails a test.
- Repeat new concurrency tests 5 times before marking them complete.

## 8. Security and design constraints

See `CLAUDE.md`, "Constraints that never change". Summary: S1 fetch safety, S2 limits and slots, one worker, no secrets in the frontend, approved design preserved, no invented endpoints, no mock data presented as real.

## 9. Release criteria

1. S3, S4 and S5 tasks are `COMPLETED`, except those the user explicitly defers.
2. A full journey works with real data from a fresh browser tab, and every failure path shows an honest state.
3. The backend suite, `tsc`, `build` and `pnpm test` are green on the release commit.
4. The S1 Linux DNS smoke test has passed.
5. It is deployed as a single worker with the trusted-proxy setting checked.
6. The user has approved the visual review of every screen.

## 10. Deferred (not implemented without explicit authorization)

- Weekly Mission generation (screen 08 shows a "not available" panel only).
- PDF and report export (download buttons hidden).
- Authentication and accounts.
- Persistent profiles or cross-session history.
- CV upload and CV-based analysis (B3, B4; D2), and CV OCR.
- Opportunity-specific advisor chat in the UI.
- Redis or multiple workers.
