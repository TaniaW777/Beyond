# Beyond — Project Roadmap

Sequential path from Beyond's current uncommitted Phase 2B implementation state to a verified v1 release, followed by non-blocking hygiene and explicitly deferred post-v1 work.

**Current baseline:** See [PROJECT_STATUS.md](./PROJECT_STATUS.md) and [GIT_RECOVERY_PLAN.md](./GIT_RECOVERY_PLAN.md).  
**Invariants (must never break):** Approved UI/Figma layouts & 4 form fields preserved; S1 protected files untouched without explicit user authorization; S2 limits/slots/budget and `--workers 1` preserved; no live Groq calls or Git writes without user authorization.

---

## A. Release-Critical Work (Critical Path to v1)

### Milestone M1 — User Visual Review & Open Release Decisions (`S4-6`, `D5`, `RELEASE_READINESS.md` §1)
- **Objective:** Obtain user sign-off on the 12 bound screens and unblock deployment/validation decisions.
- **Current status:** `Blocked` (waiting on user review).
- **Tasks:**
  1. User reviews `C:/Users/Tania/Desktop/beyond-visual-review/index.html` and `REPORT.md` (`S4-6`).
  2. Resolve open UI wording items (internal field names in cards/details, action-plan `'Verify before relying on it'` formatting, duplicate `'Back to your opportunities'` button, `/recover` empty-state wording) — implement copy/data tweaks only if user authorizes.
  3. Decide `D5` hosting target (single-worker Python 3.13 + reverse proxy), `S5-2` Linux test location, and `DQ9` Groq run authorization.
- **Dependencies:** None (gallery already generated).
- **Deliverables:** Approved `S4-6` / `S4-7`; confirmed `D5`, `S5-2`, and `DQ9` decisions.
- **Acceptance criteria:** Every screen (`F4`–`F12`, `R4`, `S4-6`) approved; hosting & test decisions recorded.
- **Tests:** Re-run `pnpm test`, `tsc`, `pnpm build`, and responsive/cursor checks only if M1 triggers any frontend text/class edits.
- **Responsible agent:** User (decisions/review) + Lead (if authorized wording adjustments follow).
- **Complexity:** Low.
- **Blocking risks:** Scope expansion into UI redesign (must stay strictly within §10 copy/data bounds).

### Milestone M2 — P0 Pre-DQ9 Reliability & Correctness Fixes *(Complete — 2026-12-13)*
- **Objective:** Eliminate confirmed defects that invalidate `DQ9` reporting, threaten cross-session advisor isolation, or silently disable the advisor guard.
- **Current status:** `Complete` (2026-12-13; verified across `973` backend tests including `217` targeted M2 tests, `5/5` concurrency repeat runs, and independent QA review).
- **Tasks:**
  1. **`[Done]` Fix `backend/tools/dq9_report.py` & `backend/tests/test_dq9_three_objective_journey.py`:** Fixed `OpportunityNextSteps.name` field lookup, added `is_strong_priority_label()` (`high-priority`, `strong fit`, `future-cycle preparation target`, excluding `moderate fit`), validated populated `candidate_id`s, surfaced `"<missing>"` evidence cleanly, and added non-empty passing/failing regression coverage.
  2. **`[Done]` Fix `AdvisorService` context race & truncation (`backend/app/advisor/chat.py`, `backend/app/advisor/context.py`):** Removed `self._current_context` write during `chat()` and passed explicit `context` to `_parse()` (`test_advisor_concurrency.py`); replaced raw `[:MAX_CONTEXT_CHARS]` slicing with 5-stage deterministic compaction preserving `report_2e.entries` and `recommendation_buckets` (`test_advisor_context_compaction.py`).
  3. **`[Done]` Harden advisor guard scanning (`backend/app/advisor/chat.py`):** Extended checks across `answer`, `key_considerations`, `facts_used`, `uncertainties`, `next_steps`, and `disclaimer`, with newline/semicolon/abbreviation-safe sentence splitting, lowercase-connector + numeric opportunity phrase extraction, exact/possessive allowed-name matching, `\b` ID boundaries, case-insensitive URL checks, and removed `"verified"` negative-bypass risk (`test_advisor_guard_fields.py`).
- **Dependencies:** None (backend/tools only; zero UI or S1 protected-file impact).
- **Deliverables:** Patched `dq9_report.py`, `chat.py`, `context.py`, `test_dq9_three_objective_journey.py`, plus new `test_advisor_concurrency.py`, `test_advisor_context_compaction.py`, and `test_advisor_guard_fields.py`.
- **Acceptance criteria:** Concurrent advisor calls cannot cross-contaminate context (`5/5` repeat pass); 5-opportunity dense context & giant buckets produce valid single-line JSON ≤ 14k chars preserving `report_2e.entries`; `dq9_report.checks()` passes/fails accurately on non-empty `opportunity_next_steps`; guard covers all 5+1 fields; full backend suite passes (`973 passed, 0 failed`).
- **Tests:** Backend `pytest -q -p no:cacheprovider` from `backend/` (`973 passed`, `217` targeted M2 tests, `5/5` concurrency stress runs).
- **Responsible agent:** Lead Orchestrator + `Agent A`, `Agent B`, `Agent C` (implementers) + `Agent D` (independent QA reviewer).
- **Complexity:** Medium.
- **Blocking risks:** Resolved cleanly; live Groq wording still verified during `M5` (`DQ9`).

### Milestone M3 — P1 Contract, Matching, Timeout Alignment & Landing Filters *(Complete — 2026-12-13)*
- **Objective:** Align `ObjectiveType`, `OpportunityMatch.objective_ids`, `"fully funded"` classification, `ClaimCategory`/compensation validation, `scoring.py` weights, and client/provider timeouts so schema, matching, and long LLM calls behave consistently under real Groq latency, and make the `#opportunities` landing-page exploration filters functional while preserving the approved visual design.
- **Current status:** `Complete` (`2026-12-13`: all 6/6 P1 issues plus landing-page exploration filter dropdowns implemented & verified with `992` backend tests, `tsc`, `237` Vitest tests across `13` files, `vite build`, regenerated contract fixtures, and live desktop/mobile browser checks).
- **Tasks:**
  1. **`[Done]` Unify `ObjectiveType` taxonomy & `OpportunityMatch.objective_ids`:** Canonicalized all 11 values in `schemas.py` (`ObjectiveType` `StrEnum` + unknown coercion to `other`), synced `objectives.py`, `profile_analyzer.py`, `queries.py`, `normalize.py`, and `frontend/src/api/types.ts`, added `OpportunityMatch.objective_ids: string[]`, and added `match.json` + enum checks to `contract.test.ts`.
  2. **`[Done]` Fix `"fully funded"` leakage & `ClaimCategory`/compensation validation:** Gated `queries.py` `"fully funded"` injection to funding-bearing objectives (`scholarship`, `fellowship`, `degree_program`, `grant`); marked `funding` `NOT_APPLICABLE` for internships (`matcher.py`) and blocked scholarship-funded `FundingFit`/`ReportFunding` on `NOT_APPLICABLE` rows (`scoring.py`, `generator.py`); added `OPPORTUNITY_TYPE` & `COMPENSATION` to `ClaimCategory` (`schemas.py`, `types.ts`) and fixed `matcher.py` verified-only compensation checks (`"paid" in "unpaid"` bug + removed unverified `raw_details`).
  3. **`[Done]` Normalize `confidence_score` over `TOTAL_WEIGHT = 105`:** Verified `confidence_score` semantics across schemas/scorer/UI/tests, preserved all 9 dimension weights unchanged, added `TOTAL_WEIGHT = sum(WEIGHTS.values())` (`105`) and `round(100 * known_weight / TOTAL_WEIGHT)` in `scoring.py`, updated `ARCHITECTURE.md` & `test_matching_2d.py`, and regenerated contract fixtures (`match.json` / `report.json`).
  4. **`[Done]` Align client vs backend LLM timeouts:** Updated `TIMEOUTS_MS.profile` & `TIMEOUTS_MS.chat` (`90s` → `195s`) in `frontend/src/api/endpoints.ts` (`180s` `GroqProvider` + `15s` margin), handled already-aborted signals in `client.ts`, kept `discover`/`verify`/`default` unchanged, and added timer/abort/no-retry regression tests (`client.test.ts`, `contract.test.ts`, `pipeline.test.ts`).
  5. **`[Done]` Make landing-page exploration filters functional (`LandingPage.tsx`, `LandingPage.test.tsx`):** Replaced the three static `<select>` + detached chevron controls (`Interest or field`, `Study level`, `Location`) with accessible custom `FilterDropdown` controls (`overflow-visible` hierarchy, chevron toggle, single-open state, `mousedown`/`touchstart`/`focusin` outside dismissal, full keyboard navigation, mobile alignment) wired with the search input to filter the three illustrative cards (with preserved 3-column desktop card width and honest `Clear filters` empty state, noting live search remains session-only via `/start`). Verified with `LandingPage.test.tsx` (`4` tests) and desktop (`1440×900`) + mobile (`375×812`) live browser checks.
- **Dependencies:** User publishes M3 edits in 3 organized pushes on `release/phase2b-integration` and reviews PR before `M4`/`M5` (`DQ9`).
- **Deliverables:** Updated backend/frontend contracts, matchers, normalized scorer, timeouts, contract fixtures, interactive landing-page filters, and regression tests.
- **Acceptance criteria:** `ObjectiveType`, `ClaimCategory`, and `OpportunityMatch.objective_ids` aligned across Python & TS; `job`/`internship` never classified `fully_funded_indicated`; verified-only compensation checks; `0 <= confidence_score <= 100` (all known → 100, none known → 0); `profile`/`chat` > `180s`; all 3 landing filters + search interactive, accessible, and responsive with approved design intact; `pytest` (`992`), `tsc`, `pnpm test` (`237`), `vite build` all green.
- **Tests:** Backend `pytest` (`992 passed`) + frontend `tsc`, `pnpm test` (`237 passed`, `13` files), `vite build` (`exit 0`), live desktop/mobile browser check (`0` console/network errors).
- **Responsible agent:** Backend Implementer + Frontend Type/Contract Agent + Independent Reviewer.
- **Complexity:** Medium.
- **Blocking risks:** Changing `WEIGHTS` or `ClaimCategory` requires careful verification of existing 2D/2E/DQ5 assertions (`CLAUDE.md` rule: never weaken existing tests without documented justification).

### Milestone M4 — Documentation Synchronization *(Complete — 2026-12-13)*
- **Objective:** Synchronize remaining stale project documentation (`README.md`, `docs/RELEASE_READINESS.md`, `backend/app/main.py` docstrings/comments) with the implemented and merged M2/M2.5/M3 codebase (`origin/main` `d4251883`), while preserving historical snapshots and decisions. *(Original Git recovery and M3 PR merge to `main` completed ahead of M4 via M2.5 and M3.)*
- **Current status:** `Complete` (`2026-12-13` on branch `docs/m4-documentation-sync` off `origin/main` `d4251883`).
- **Tasks:**
  1. **`[Done]` Synchronize `README.md`:** Documented 4 active profile text fields (CV deferred per `D2`), actual Phases `1–2G` + `S1–S3` + `DQ1–DQ8` + `M2`/`M3` status (`992`/`237` local tests vs pending `S4-6`/`DQ9`/`S5-2`/`S5-3`–`S5-5`), unwired Cloudflare/OpenRouter placeholders, updated tech/session persistence & canonical error-envelope notes, refreshed 47-path repository structure tree (removing non-existent `docs/icons/`), and added `2F`/`2G` + roadmap links.
  2. **`[Done]` Update `docs/RELEASE_READINESS.md` cleanly:** Added post-M2/M2.5/M3 top addendum, resolved `§4.2` font self-contradiction cleanly, clarified `.env.example` / `.env` loading and M3 `195 s` client timeouts, noted `§2.4` internship compensation fix in M3 and local-only `backend/requirements.txt`, and preserved `2026-11-29` `§0`, `§5`, and `Appendix A` explicitly as historical baseline records.
  3. **`[Done]` Update `backend/app/main.py` docstrings/comments only:** Refreshed module docstring (`lines 1–12`) and Phase 2B section comment (`lines 270–275`) while leaving runtime `version`, `/health` `"phase"`, API notes, and logic untouched.
- **Dependencies:** M3 PR merged to `origin/main` (`d4251883`).
- **Deliverables:** Updated `README.md`, `docs/RELEASE_READINESS.md`, `backend/app/main.py` comments/docstrings, `docs/PROJECT_ROADMAP.md`, and `docs/EXECUTION_LOG.md` pushed on `docs/m4-documentation-sync` (user reviews and merges PR manually).
- **Acceptance criteria:** Zero stale audit claims remain; all `47` `README` paths verified on disk; `main.py` diff doc-only; `py_compile` & `pytest` (`992 passed`) green; all 7 S1 files intact and `backend/requirements.txt` local-only.
- **Tests:** `py_compile app/main.py` + `pytest -q -p no:cacheprovider` (`992 passed, 0 failed, 0 skipped`), path verification (`47/47`), stale-phrase scan (`0` matches), `git diff --check`.
- **Responsible agent:** Lead (doc sync & M4 publication to branch) + **User** (M4 PR review & merge to `main`).
- **Complexity:** Low.
- **Blocking risks:** None (PR merge to `main` awaits manual user review).

### Milestone M5 — Real-Provider Validation (`DQ9`)
- **Objective:** Validate real Groq inference, `browser_search` JSON extraction, objective parsing (`U1`–`U4`), rate-limit/429 resilience (`H1`–`H2`), and live advisor wording end to end.
- **Current status:** `Blocked` (requires user Groq authorization and local `backend/.env`).
- **Tasks:**
  1. User provides `backend/.env` with `GROQ_API_KEY` (never committed) and authorizes the ~60-call 3-journey protocol (`RELEASE_READINESS.md` §3).
  2. Run `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1` + `pnpm dev` and execute the 3 benchmark journeys.
  3. Run `backend.tools.dq9_report` after each journey; record `U1`–`U4`, `H1`–`H2`, `duration_ms`, and settle `Q8` / `Q13`.
- **Dependencies:** M2, M3, M4 (or pre-merge local run), user authorization.
- **Deliverables:** Completed `dq9_run1..3.md` reports (kept outside Git), settled `Q8`/`Q13` decisions, updated `EXECUTION_LOG.md`.
- **Acceptance criteria:** Every `dq9_report` check is `PASS` or `n/a`; 0 wrong-type leaks; honest labels/unknowns; advisor obeys epistemic rules.
- **Tests:** Live manual 3-journey browser/API run + `dq9_report.py`.
- **Responsible agent:** User (API authorization & key) + Lead/QA (report review).
- **Complexity:** Medium.
- **Blocking risks:** Groq free-tier quota exhaustion mid-run or target sites blocking fetches.

### Milestone M6 — Linux Verification & Production Deployment (`S5-1`–`S5-5`)
- **Objective:** Verify S1 DNS safety on Linux, deploy single-worker backend + built frontend behind HTTPS reverse proxy, and verify live production behavior.
- **Current status:** `Blocked` (`S5-2` no Linux env; `S5-3`–`S5-5` waiting on `D5` hosting).
- **Tasks:**
  1. **`S5-2`:** Run `pytest tests/test_safe_http.py` and live `DnsResolver` lookup on Linux target host (or user-approved `python:3.13` Docker container).
  2. **`S5-1` / `S5-3` / `S5-4`:** Provision server `.env`, install `requirements.txt -c constraints.txt`, run `uvicorn ... --workers 1`, configure HTTPS reverse proxy (`X-Forwarded-For` + `TRUSTED_PROXY_HOPS`, SPA `index.html` fallback, read timeout ≥ `600s`–`1,020s` tuned from `DQ9` `duration_ms`).
  3. **`S5-5`:** Verify `/health`, `/api/status`, per-IP proxy limits, bundle secret scan, 1 real journey, and check `AI_DISCLOSURE` (`frontend/src/copy.ts`) against Groq's published privacy/retention terms.
- **Dependencies:** M1 (`D5`), M4 (PR merged), M5 (`DQ9` timing data); requires user deployment authorization.
- **Deliverables:** Running production deployment; logged `S5-2` and `S5-5` verification evidence.
- **Acceptance criteria:** All 6 release criteria in `EXECUTION_PLAN.md` §9 satisfied.
- **Tests:** Linux `test_safe_http.py`, production `/health` & `/api/status`, 1 real E2E journey, per-IP limit test behind proxy.
- **Responsible agent:** User (infrastructure/deployment authorization) + Lead/QA.
- **Complexity:** Medium–High.
- **Blocking risks:** Proxy timeout drops on `/api/discover`, misconfigured `TRUSTED_PROXY_HOPS`, or Groq terms mismatch requiring disclosure copy update.

---

## B. Important but Non-Blocking Work (Quality & Coverage Hardening)

| ID | Task | Why Useful | Dependencies | Complexity | Verification |
|---|---|---|---|---|---|
| **NB1** | Expand `frontend/src/screens/results.test.tsx` & `App.test.tsx` | Cover untested §7.6 discovery banners (`partial`, `search_busy`, `fallback_success`), `Advisor` subfields/suggested prompts, `Detail` source link, and `SessionLostNotice` across all routes (`R4`). | None | Low | `pnpm test` passes with new assertions. |
| **NB2** | Fix Vitest single-file quirk (`frontend/src/test/setup.ts`) & `test_limits.py:380` load flakiness | Allows fast per-file test runs (`pnpm exec vitest run <file>`) and reduces CI timing noise. | None | Low | `pnpm exec vitest run src/api/client.test.ts` passes. |
| **NB3** | Wrap `Limiter._admit` step 2 in `try/except`, replace `@app.on_event("startup")` with `lifespan`, and persist `names` or retry details across reload | Eliminates plain Starlette 500 edge case, removes FastAPI deprecation warning, improves reload UX on failed verify rows. | None | Low | Backend `pytest` + `state.test.ts` pass. |
| **NB4** | Resolve `ui/report.tsx` TOC anchor scrolling *(note: `LandingPage.tsx` `Discovery filters` resolved in M3)* | Improves report navigation if user authorizes minor behavior wiring without altering Figma visual styling. | User approval (`CLAUDE.md` UI rule) | Low | `pnpm test` + visual check. |
| **NB5** | Code-split frontend bundle to clear Vite >500 kB chunk warning & review `httpx` in `backend/requirements.txt` | Smaller initial bundle; leaner prod venv (note: `requirements.txt` is S1-protected — needs explicit approval). | User approval for `requirements.txt` | Low | `pnpm build` clean; clean prod venv `pip check`. |

---

## C. Deferred Future Development (Post-v1 Backlog — Require Explicit Authorization)

1. **CV Upload, Parsing & CV-in-Analysis (`B3`, `B4`, Decision `D2`):** `PUT/GET/DELETE /api/session/{id}/cv`, `pypdf` / `defusedxml` integration, PII redaction, and fenced CV prompt injection guards.
2. **Non-HTML Official Document Extraction (`fetcher.py`):** Safely parse official PDF/DOCX program calls (`OFFICIAL_DOCUMENT`).
3. **Weekly Strategic Mission Generation (Screen 08 `/mission`):** Backend generator and interactive weekly refresh flow.
4. **PDF / Report Export:** Enable download actions on `/profile`, `/action-plan`, and `/guide`.
5. **Opportunity-Specific Advisor UI & User-Link Ingestion:** Expose `opportunity_id` focus selector on `/opportunity` → `/advisor`, and wire `UserLinksSource.add_link` endpoint/UI.
6. **Multi-Provider LLM Failover & Multi-Worker Persistence:** Implement Cloudflare Workers AI / OpenRouter providers (`llm/groq.py`), optional Redis session/rate-limit store for multi-worker scaling, and optional accounts/history.

---

## Critical Path & Parallel Execution Map

```text
Critical Path:  [M1 Visual Review / Decisions] ──┐
                [M2 P0 Fixes (DONE)] ─► [M3 P1] ─┼─► [M4 Git Commit & PR] ─► [M5 DQ9 Live Groq] ─► [M6 S5-2 Linux + Deploy]
                                                 │
Parallelizable:  M1 (User) ║ M3 (Backend/Frontend types) ║ NB1–NB3 (QA/Tech Debt)
```
