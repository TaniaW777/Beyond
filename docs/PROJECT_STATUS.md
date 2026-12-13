# Beyond — Project Status

**Last updated:** 2026-12-13  
**Git baseline:** Branch `release/phase2b-integration` at `b4a2f77e415f4b166d87d1b5ae35bdbe9d1d55eb` (`39` M2.5 commits `C1–C39` published on GitHub above `origin/main` `3cbbe07`). `feat/screen-13-recover-and-continue` (`9d8375c`) and local `main` (`5b35277`) remain untouched locally.  
**Working tree:** `31` uncommitted local entries (`30 M`, `1 ??`, `0` staged): `30` intended M3 publication files across 3 organized pushes (`Backend contracts & verification`, `Matching & API integration`, `Landing page & documentation`) plus excluded protected `backend/requirements.txt` (`M`, SHA-256 `138BB251…E7AF`). *(Post-M2.5 snapshot: before M3 edits, only `backend/requirements.txt` and M2.5 closeout doc edits remained local.)*  
**Related trackers:** [PROJECT_ROADMAP.md](./PROJECT_ROADMAP.md) · [GIT_RECOVERY_PLAN.md](./GIT_RECOVERY_PLAN.md) · [EXECUTION_PLAN.md](./EXECUTION_PLAN.md) · [EXECUTION_LOG.md](./EXECUTION_LOG.md) · [RELEASE_READINESS.md](./RELEASE_READINESS.md)

---

## 1. Current Stage

- **Development stage:** Phase 2B integration for Beyond v1 is **feature-complete**, Milestone **M2** (P0 reliability fixes), Milestone **M2.5** (`39` commits / `6` pushes / `160` files on `origin/release/phase2b-integration` at `b4a2f77`), and Milestone **M3** (all `6/6` P1 issues plus interactive landing-page exploration filters & card filtering) are **complete**.
- **Release stage:** Four release gates remain open: user visual/wording sign-off (`S4-6`), live Groq validation (`DQ9`), Linux `S1` DNS smoke test (`S5-2`), single-worker hosting/reverse-proxy provisioning (`D5`, `S5-3`–`S5-5`), plus user commit/push of M3 changes and explicit decisions on `backend/requirements.txt` and merging `release/phase2b-integration` to `main`.

---

## 2. Product Scope Snapshot

### In Scope for v1 Release
- **4 active intake fields** (`immediate_priority` required, `personal_story_background`, `target_fields_specializations`, `career_goals`; CV upload deferred per `D2`).
- **4 session-only deliverables** across `/` and 12 bound screens:
  1. Strategic Profile Analysis (`2A`, `/profile`, structured `Objective` extraction)
  2. Up to 5 checked, fit-ranked opportunities (`2B`–`2D`, `/opportunities`, `/opportunity`) via Groq `browser_search` + OFY curated fallback
  3. Opportunity Report (`2E`) and 30-day / 3–6-month Strategic Action Plan (`2F`, `/action-plan`)
  4. Grounded Strategic Advisor Chat (`2G`, `/advisor`)
- **Session-only privacy & protection:** Single-worker (`--workers 1`), in-memory rolling 1h TTL sessions (`500` max), `S1` SSRF protection, `S2` rolling-window rate limits/slots/200K daily search budget, `R1` rerun snapshots, `R2` reload recovery, `R3` explicit `data-nav` navigation, `R4` session-lost banner.

### Explicitly Deferred (Not Release Blockers)
- CV upload, parsing, and CV-in-analysis (`B3`, `B4`, `pypdf`, `defusedxml`, CV OCR — Decision `D2`).
- Weekly Mission generation (Screen 08 `/mission` displays `"not available"` guidance panel only).
- PDF / report export (download buttons hidden).
- Authentication, user accounts, persistent profiles, cross-session history, Redis / multi-worker.
- Opportunity-specific advisor focus in the UI (backend accepts `opportunity_id`, UI does not send it).
- Secondary LLM providers (Cloudflare Workers AI, OpenRouter `:free` — unwired; fail fast at startup), `registry_booster`, user-link ingestion UI/API (`UserLinksSource.add_link` has no caller), and non-HTML (PDF/DOCX) verification text extraction.

---

## 3. Milestone Status by Verification Level

| Level | Workstreams & Evidence |
|---|---|
| **Visually reviewed & approved** | Static Figma baseline (`Screens 01–13`, `HEAD 9d8375c`); `F3` (`/start`), `F13` (`/guide` + `End session`), `F14` (`/mission` stub) approved 2026-11-07 *(2026-11-28/29 responsive & cursor changes across all 12 screens await confirmation in `S4-6`; landing-page exploration filter dropdowns browser-verified at `1440×900` & `375×812` on `2026-12-13` with approved design preserved)*. |
| **Validated with real external services** | **None on current codebase.** `DQ9` real Groq validation (`BLOCKED` on user authorization), `S5-2` Linux DNS test (`BLOCKED` on Windows), and `S5-5` production checks (`NOT_STARTED`) have not run. |
| **Tested locally (fakes / simulated providers)** | `S1` (Windows unit suite), `S2`, `Phases 0–2G`, `B1`–`B2`, `B5`–`B8`, `F1`–`F2`, `F4`–`F12`, `R1`–`R4`, `DQ1`–`DQ8`, `DQ9` simulated journey (`test_dq9_three_objective_journey.py`), `S4-1`–`S4-7` automated/simulated checks. |
| **Implemented (target environment pending)** | `S5-1` deployment configuration prep (`backend/config.py`, `.env.example`, `backend/requirements.txt` pinned, `backend/requirements-dev.txt`, `backend/constraints.txt`, `RELEASE_READINESS.md` §4 checklist). No `.env` exists locally yet. |

---

## 4. Validation Evidence Ledger

| Check | Date | Outcome | Scope / Notes |
|---|---|---|---|
| Backend `pytest` (`backend/`, `PYTHONDONTWRITEBYTECODE=1`) | 2026-12-13 | **992 passed, 0 failed, 0 skipped** (3 warnings, 23.44s) | Verified directly after all M3 backend edits (`+19` tests over `973`; fakes/loopback only, no Groq). |
| Frontend `npx tsc --noEmit` (`frontend/`) | 2026-12-13 | **Exit 0** | Verified directly after M3 API/contract updates and `LandingPage` filter implementation. |
| Secret & Figma CDN scan (`frontend/src`, `dist`, `public`) | 2026-12-13 | **0 matches** | Verified during M2.5 Push 5 (`gsk_`, `GROQ_API_KEY`, `static.figma.com`). |
| Frontend `pnpm test` (`vitest run`) | 2026-12-13 | **237 passed, 0 failed, 0 skipped** (13 files, 19.20s) | Verified directly after M3 API/timeout tests (`+9`) and `LandingPage.test.tsx` (`+4`) over `224`. |
| Frontend `vite build` (`--outDir <scratch>`) | 2026-12-13 | **Exit 0** (47 modules, 563ms) | Verified directly after final `LandingPage` edits; emits Vite `>500 kB` chunk warning (`581.55 kB` JS / `116.23 kB` gzip). |
| Live landing-page browser check (`1440×900` & `375×812`) | 2026-12-13 | **Pass (`0` console/network errors)** | Verified dropdown toggle, chevron click, single-open state, keyboard navigation, outside click, card filtering (`354.93px` width), empty state/`Clear filters`, and unclipped mobile menu bounds (`21.85–335.20px`). |
| Full-screen UAT, responsive (`72/72`), cursor (`104/104`), clean venvs | 2026-11-29 *(documented only)* | Recorded as passing in `EXECUTION_LOG.md` / `RELEASE_READINESS.md` | Not re-executed across Screens 01–12 during this pass. |

---

## 5. Known Defects & Technical Constraints

### Confirmed Code / Tooling Defects (Verified in Source)
- **Resolved in Milestone M2 (2026-12-13):**
  1. ~~Broken DQ5 check in `backend/tools/dq9_report.py` & `test_dq9_three_objective_journey.py`~~ -> Fixed `name` field lookup, `is_strong_priority_label()` (`high-priority`, `strong fit`, `future-cycle preparation target`, excluding moderate fit), candidate ID validation, `"<missing>"` rendering, and added non-empty regression coverage.
  2. ~~`AdvisorService._current_context` concurrency race (`backend/app/advisor/chat.py`)~~ -> Removed shared mutable `_current_context` state during `chat()`, passed explicit `context` to `_parse()`, verified across `5/5` multi-session concurrent runs.
  3. ~~Advisor context JSON truncation (`backend/app/advisor/context.py`)~~ -> Replaced raw slicing with 5-stage deterministic structured compaction guaranteeing valid single-line JSON `<= 14,000` chars preserving `report_2e.entries` and `recommendation_buckets`.
  4. ~~Advisor guard text-scan gaps (`backend/app/advisor/chat.py`)~~ -> Extended guard checks across `answer`, `key_considerations`, `facts_used`, `uncertainties`, `next_steps`, and `disclaimer`, with abbreviation/newline/semicolon sentence splitting, lowercase-connector + numeric opportunity phrase extraction, `\b` ID boundaries, exact/possessive allowed-name matching, case-insensitive URL checks, and removed `"verified"` negative-bypass risk.

### Resolved Code / Contract Defects (M3 — 2026-12-13, Issues 1–6 + Landing Filters)
- **Resolved in Milestone M3 (Issues 1–6 & Landing-Page Exploration Filters):**
  1. ~~`ObjectiveType` drift (`backend` vs `frontend`)~~ -> Defined canonical 11-value `ObjectiveType` `StrEnum` in `schemas.py` (`internship`, `job`, `part_time_job`, `scholarship`, `fellowship`, `degree_program`, `research_position`, `training`, `competition`, `grant`, `other`) with unknown-value coercion to `other`, aligned `objectives.py`, `profile_analyzer.py`, `queries.py`, `matching/normalize.py`, and `frontend/src/api/types.ts`.
  2. ~~Missing `OpportunityMatch.objective_ids` on frontend~~ -> Added `objective_ids: string[]` to `OpportunityMatch` (`frontend/src/api/types.ts`) and added `match.json` schema + populated/empty validation to `contract.test.ts`.
  3. ~~`"fully funded"` leakage into jobs and internships~~ -> Restricted `intent.funding_requirement` `"fully funded"` query injection in `queries.py` to `(scholarship, fellowship, degree_program, grant)`; marked `funding` `NOT_APPLICABLE` for internships alongside jobs (`matcher.py`); guarded `funding_fit_of` (`scoring.py`) and `ReportFunding` (`reporting/generator.py`) against classifying `NOT_APPLICABLE` employment/internship opportunities as scholarship-funded.
  4. ~~`ClaimCategory` & unverified compensation mismatch~~ -> Added `OPPORTUNITY_TYPE` and `COMPENSATION` to `ClaimCategory` (`schemas.py` & `types.ts`), added safe legacy `c.field` lookup (`claims.py`, `matcher.py`, `generator.py`), and fixed `matcher.py` compensation check (`"paid" in "unpaid"` dead-code bug & unverified `raw_details` leakage) to evaluate verified claims only.
  5. ~~Scoring weights total `105` unnormalized (`scoring.py`)~~ -> Confirmed `confidence_score` represents percentage of weighted dimensions with known values across all 9 dimensions (`TOTAL_WEIGHT = sum(WEIGHTS.values()) = 105`), preserved all 9 weights unchanged, normalized `round(100 * known_weight / TOTAL_WEIGHT)` in `score_dimensions()`, updated `test_matching_2d.py`, and regenerated contract fixtures (`match.json` / `report.json`: `20 -> 19`).
  6. ~~Frontend/backend timeout mismatch (`profile`/`chat` `90s` vs Groq `180s`)~~ -> Aligned `TIMEOUTS_MS.profile` and `TIMEOUTS_MS.chat` to `195_000 ms` (`180s` `GroqProvider` socket timeout + `15s` margin), preserved `discover` (`1,020s`), `verify` (`120s`), `default` (`15s`), and ensured already-aborted `AbortSignal`s abort immediately (`client.ts`).
  7. ~~Static `#opportunities` exploration filters (`LandingPage.tsx`)~~ -> Replaced static `<select>` + non-interactive chevrons (`Interest or field`, `Study level`, `Location`) with accessible custom `FilterDropdown` controls (`overflow-visible`, chevron toggle, single-open coordination, mouse/touch/`focusin` outside close, full keyboard navigation, mobile viewport alignment) connected alongside the search input to `[data-name="Example results"]` (`Scholarship`, `Internship`, `Training program`) with preserved 3-column desktop card width and honest `Clear filters` empty state (no public catalog search endpoint; live search remains session-only via `/start`), verified by `LandingPage.test.tsx` (`4` tests) and live browser inspection (`1440×900` & `375×812`).

### Infrastructure & Operational Constraints
- **Single worker required (`--workers 1`):** Sessions, rolling-window rate limits, concurrency slots, and the 24h search budget are in-process memory; restarts wipe sessions and reset limits.
- **Reverse-proxy timeout:** `POST /api/discover` worst-case duration is ~16.5 min (`endpoints.ts` timeout `1,020s`); reverse proxies need `>= 600s` (ideally `1,020s`) read timeouts.
- **Unverified Linux DNS (`S5-2`)** & **dev `0.0.0.0:8443` Vite host binding (`vite.config.ts:35`)**.
- **Vitest single-file quirk:** `pnpm exec vitest run <file>` fails in `src/test/setup.ts`; run full `pnpm test`.

---

## 6. Release Blockers & Next Action

**Blocking gates:**
1. User commit/push of M3 changes and PR/merge decision for `release/phase2b-integration` → `main` and `backend/requirements.txt`.
2. User visual & wording approval (`S4-6` → `S4-7`) on `C:/Users/Tania/Desktop/beyond-visual-review/` (`index.html`, `REPORT.md`).
3. Live Groq `DQ9` validation run (requires user authorization).
4. Linux `S5-2` DNS smoke test & `D5` hosting/reverse-proxy deployment (`S5-3`–`S5-5`).

**Immediate next action:** Review and commit/push the completed M3 changes under your Git workflow alongside **M1** `S4-6` visual review ([RELEASE_READINESS.md](./RELEASE_READINESS.md) §1), then proceed to **M5** live Groq `DQ9`.
