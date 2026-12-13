# Beyond — Project Status

**Last audited:** 2026-12-13  
**Git baseline:** Branch `feat/screen-13-recover-and-continue`, `HEAD` `9d8375c` (`2026-11-07`, tree byte-identical to `origin/main` `3cbbe07`). Local `main` (`5b35277`) is 33 commits behind `origin/main`.  
**Working tree:** Uncommitted local changes across S1–S4, B1–B8, F1–F14, R1–R4, DQ1–DQ8, fonts, cursor fixes, dependency pinning, and tracking docs (see [GIT_RECOVERY_PLAN.md](./GIT_RECOVERY_PLAN.md) for the exact per-file inventory).  
**Related trackers:** [PROJECT_ROADMAP.md](./PROJECT_ROADMAP.md) · [GIT_RECOVERY_PLAN.md](./GIT_RECOVERY_PLAN.md) · [EXECUTION_PLAN.md](./EXECUTION_PLAN.md) · [EXECUTION_LOG.md](./EXECUTION_LOG.md) · [RELEASE_READINESS.md](./RELEASE_READINESS.md)

---

## 1. Current Stage

- **Development stage:** Phase 2B integration for Beyond v1 is **feature-complete in the local working tree**, and Milestone **M2** (P0 reliability fixes) is **complete and verified** (`2026-12-13`, `973` backend tests green).
- **Release stage / M2.5:** **M2.5 package corrected and validated for manual Git execution** (`39` commits across `6` sequential pushes covering `160` files, with protected `backend/requirements.txt` held local-only unless explicitly authorized). **Milestone M3** (P1 contract/weights/timeouts) is **paused** until the user executes and verifies M2.5. Four release gates remain open: user visual/wording sign-off (`S4-6`), M3 fixes after M2.5, live Groq validation (`DQ9`), Linux `S1` DNS smoke test (`S5-2`), and single-worker hosting/reverse-proxy provisioning (`D5`, `S5-3`–`S5-5`).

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
| **Visually reviewed & approved** | Static Figma baseline (`Screens 01–13`, `HEAD 9d8375c`); `F3` (`/start`), `F13` (`/guide` + `End session`), `F14` (`/mission` stub) approved 2026-11-07 *(2026-11-28/29 responsive & cursor changes across all 12 screens await confirmation in `S4-6`)*. |
| **Validated with real external services** | **None on current codebase.** `DQ9` real Groq validation (`BLOCKED` on user authorization), `S5-2` Linux DNS test (`BLOCKED` on Windows), and `S5-5` production checks (`NOT_STARTED`) have not run. |
| **Tested locally (fakes / simulated providers)** | `S1` (Windows unit suite), `S2`, `Phases 0–2G`, `B1`–`B2`, `B5`–`B8`, `F1`–`F2`, `F4`–`F12`, `R1`–`R4`, `DQ1`–`DQ8`, `DQ9` simulated journey (`test_dq9_three_objective_journey.py`), `S4-1`–`S4-7` automated/simulated checks. |
| **Implemented (target environment pending)** | `S5-1` deployment configuration prep (`backend/config.py`, `.env.example`, `backend/requirements.txt` pinned, `backend/requirements-dev.txt`, `backend/constraints.txt`, `RELEASE_READINESS.md` §4 checklist). No `.env` exists locally yet. |

---

## 4. Validation Evidence Ledger

| Check | Date | Outcome | Scope / Notes |
|---|---|---|---|
| Backend `pytest` (`backend/`, `PYTHONDONTWRITEBYTECODE=1`) | 2026-12-13 | **973 passed, 0 failed** (3 deprecation warnings, 24.44s) | Verified directly after M2 completion (`873` + `100` new M2 tests; `217` targeted M2 tests pass; fakes/loopback only, no Groq). |
| Frontend `npx tsc --noEmit` (`frontend/`) | 2026-12-13 | **Exit 0** | Verified directly. |
| Secret & Figma CDN scan (`frontend/src`, `dist`, `public`) | 2026-12-13 | **0 matches** | Verified directly (`gsk_`, `GROQ_API_KEY`, `static.figma.com`). |
| Frontend `pnpm test` (`vitest run`) | 2026-12-13 | **224 passed, 0 failed** (12 files, 32.57s) | Verified directly (`npx tsc --noEmit` + `pnpm test`). |
| Frontend `vite build` (`--outDir <scratch>`) | 2026-12-13 | **Exit 0** (47 modules, 1.33s) | Verified directly; emits Vite `>500 kB` chunk warning (`585.35 kB` JS / `114.60 kB` gzip). |
| Browser UAT, responsive (`72/72`), cursor (`104/104`), clean venvs | 2026-11-29 *(documented only)* | Recorded as passing in `EXECUTION_LOG.md` / `RELEASE_READINESS.md` | Not re-executed during this audit. |

---

## 5. Known Defects & Technical Constraints

### Confirmed Code / Tooling Defects (Verified in Source)
- **Resolved in Milestone M2 (2026-12-13):**
  1. ~~Broken DQ5 check in `backend/tools/dq9_report.py` & `test_dq9_three_objective_journey.py`~~ -> Fixed `name` field lookup, `is_strong_priority_label()` (`high-priority`, `strong fit`, `future-cycle preparation target`, excluding moderate fit), candidate ID validation, `"<missing>"` rendering, and added non-empty regression coverage.
  2. ~~`AdvisorService._current_context` concurrency race (`backend/app/advisor/chat.py`)~~ -> Removed shared mutable `_current_context` state during `chat()`, passed explicit `context` to `_parse()`, verified across `5/5` multi-session concurrent runs.
  3. ~~Advisor context JSON truncation (`backend/app/advisor/context.py`)~~ -> Replaced raw slicing with 5-stage deterministic structured compaction guaranteeing valid single-line JSON `<= 14,000` chars preserving `report_2e.entries` and `recommendation_buckets`.
  4. ~~Advisor guard text-scan gaps (`backend/app/advisor/chat.py`)~~ -> Extended guard checks across `answer`, `key_considerations`, `facts_used`, `uncertainties`, `next_steps`, and `disclaimer`, with abbreviation/newline/semicolon sentence splitting, lowercase-connector + numeric opportunity phrase extraction, `\b` ID boundaries, exact/possessive allowed-name matching, case-insensitive URL checks, and removed `"verified"` negative-bypass risk.

### Remaining Open Code / Contract Defects (Tracked in M3)
1. **`ObjectiveType` & match contract drift:** `objectives.py` / `schemas.py` allow `training` & `competition` (no `grant`), while `queries.py`, `normalize.py`, and `frontend/src/api/types.ts` define `grant` (no `training` / `competition`). `types.ts` also omits `OpportunityMatch.objective_ids` (unvalidated by `contract.test.ts`), and `queries.py:213-214` leaks `"fully funded"` into job/internship queries when `intent.funding_requirement` is set.
2. **`ClaimCategory` & unverified compensation check:** `schemas.py` omits `opportunity_type` and `compensation` from `ClaimCategory` (planned in `DISCOVERY_IMPROVEMENT_PLAN.md` §3.5), and `matcher.py:506` scans unverified `v.candidate.raw_details` for paid/unpaid checks.
3. **Scoring weights sum to 105 (`backend/app/matching/scoring.py:18-32`):** Weighted dimensions sum to `105` instead of `100`, inflating `confidence_score` above 100 when all 9 dimensions are known.
4. **Timeout mismatch (`frontend/src/api/endpoints.ts:22,25` vs `backend/app/llm/groq.py:50`):** Frontend `profile` and `chat` requests time out at `90s`, whereas `GroqProvider` uses a `180s` socket timeout per attempt across chain retries.

### Infrastructure & Operational Constraints
- **Single worker required (`--workers 1`):** Sessions, rolling-window rate limits, concurrency slots, and the 24h search budget are in-process memory; restarts wipe sessions and reset limits.
- **Reverse-proxy timeout:** `POST /api/discover` worst-case duration is ~16.5 min (`endpoints.ts` timeout `1,020s`); reverse proxies need `>= 600s` (ideally `1,020s`) read timeouts.
- **Unverified Linux DNS (`S5-2`)** & **dev `0.0.0.0:8443` Vite host binding (`vite.config.ts:35`)**.
- **Vitest single-file quirk:** `pnpm exec vitest run <file>` fails in `src/test/setup.ts`; run full `pnpm test`.

---

## 6. Release Blockers & Next Action

**Blocking gates:**
1. User visual & wording approval (`S4-6` → `S4-7`) on `C:/Users/Tania/Desktop/beyond-visual-review/` (`index.html`, `REPORT.md`).
2. Pre-DQ9 P1 contract/scoring/timeout alignment (`M3` in [PROJECT_ROADMAP.md](./PROJECT_ROADMAP.md)). *(M2 P0 fixes completed 2026-12-13.)*
3. Safe Git recovery & commit/PR publication of the uncommitted working tree ([GIT_RECOVERY_PLAN.md](./GIT_RECOVERY_PLAN.md)).
4. Live Groq `DQ9` validation run (requires user authorization).
5. Linux `S5-2` DNS smoke test & `D5` hosting/reverse-proxy deployment (`S5-3`–`S5-5`).

**Immediate next action:** User runs the **M2.5 manual Git execution guide** (`39` commits, `6` sequential pushes on `release/phase2b-integration` with `160` files + `backend/requirements.txt` held local-only) alongside **M1** `S4-6` visual review ([RELEASE_READINESS.md](./RELEASE_READINESS.md) §1). **M3** remains paused until M2.5 completes and is verified on GitHub.
