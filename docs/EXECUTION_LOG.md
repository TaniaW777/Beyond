# Beyond — Execution Log

## Current state

| | |
|---|---|
| Phase | M2, M2.5, M3 & M4 COMPLETED (`2026-12-13`; M3 merged into `origin/main` `d4251883`; M4 documentation sync ready on `docs/m4-documentation-sync`) |
| Current task | User PR review & merge of `docs/m4-documentation-sync` → `main`, M1 S4-6 visual review, then M5 live Groq DQ9 |
| Last completed | 2026-12-13: M4 documentation synchronization (`README.md`, `RELEASE_READINESS.md`, `backend/app/main.py` docstrings/comments, `PROJECT_ROADMAP.md`, `EXECUTION_LOG.md`) |
| Next task | User reviews & merges `docs/m4-documentation-sync` → `main` and completes M1 `S4-6` before M5 `DQ9` |
| Blocked | DQ9 real run (Groq authorization); S4-6/S4-7 (visual review); S5-3/S5-4 (hosting, D5); S5-2 (no Linux env) |
| Waiting on user | Manual PR review/merge for `docs/m4-documentation-sync` → `main`, explicit decision on `backend/requirements.txt`, and M1 `S4-6` |
| Last full run | 2026-12-13 (post-M4): backend `py_compile app/main.py` exit `0` + `pytest` `992 passed, 0 failed, 0 skipped` (3 warnings); post-M3 frontend checks: `tsc --noEmit` exit `0`, `pnpm test` `237 passed` (`13` files), `vite build` exit `0`, desktop & mobile (`375×812`) live browser check pass (`0` console/network errors) |
| Repository | branch `docs/m4-documentation-sync` created directly from `origin/main` (`d42518830fb384d3b73efe585a8709df305e1f1e`); `backend/requirements.txt` (` M`, SHA-256 `138BB251…E7AF`) remains local-only and excluded |

## Outstanding failures

None.

## Known limitations carried forward

- S1: the Linux DNS smoke test hasn't run yet (S5-2); `backend/requirements.txt` (pinning `dnspython==2.9.2`) remains local-only until explicitly authorized.
- S2:
  - the `test_snapshot_commit_cost_within_budget` test depends on timing (median ≤ 5 ms);
  - memory measures below the spec figures, so the test only bounds it from above;
  - a crash while building the limiter snapshot returns Starlette's plain 500.
- Real Groq output has not been validated through the new screens (all journey runs used simulated providers or a placeholder key).
- Dev only: the Vite dev server listens on 0.0.0.0 (existing Figma Make config), so in development the `/api` proxy is reachable from the local network.
- DQ6: the session-level slot-busy `retry_after_s` is still not part of the session summary; the per-query `retry_after_s`/`attempts` added by DQ3 are recorded inside `query_runs`.

## Entries

### 2026-12-13 — Milestone M4: Documentation Synchronization (README, RELEASE_READINESS, main.py docstrings)
- **Git sync & branch setup:** Fetched `origin`, confirmed live `origin/main` at `d42518830fb384d3b73efe585a8709df305e1f1e` (matching `release/phase2b-integration` `627e272` with 0 tree diff), and created clean branch `docs/m4-documentation-sync` directly from `origin/main` while preserving local-only ` M backend/requirements.txt` (`SHA-256 138BB251…E7AF`).
- **`README.md`:** Updated profile analysis description to 4 active text inputs (CV upload deferred per `D2`), replaced obsolete Phase 2B `"deliberately stops before..."` status with Phases `1–2G` + `S1–S3` + `DQ1–DQ8` + `M2`/`M3` (`992`/`237` local tests vs open release gates `S4-6`, `DQ9`, `S5-2`, `S5-3`–`S5-5`), annotated Cloudflare Workers AI and OpenRouter `:free` as deferred/unwired placeholders, updated `Technology` stack + session persistence, corrected stale `{"detail": ...}` claim to reflect unified `B7` `{"error": ...}` envelope, refreshed the 47-path project tree (removing non-existent `docs/icons/`), and added `2F`/`2G` + `PROJECT_ROADMAP.md`/`PROJECT_STATUS.md` links to `Roadmap`.
- **`docs/RELEASE_READINESS.md`:** Added top Post-M2/M2.5/M3 Addendum linking `PROJECT_STATUS.md`, clarified `§2.4` internship compensation note as resolved in M3, resolved `§4.2` internal font CDN/empty-folder contradiction cleanly, clarified root `.env.example` / `.env` loading and M3 `195 s` client timeouts in `§4.1`, and preserved `2026-11-29` `§0`, `§5`, and `Appendix A` explicitly as historical baseline records (noting `backend/requirements.txt` remains local-only in Git).
- **`backend/app/main.py` (doc-only):** Updated module docstring (`lines 1–12`) and Phase 2B section comment (`lines 270–275`) explaining `/api/discover` returns unverified candidates and verification runs separately via `POST /api/verify`; preserved `version="0.1.0-phase1"`, `/health` `"phase": "1-foundation"`, API `note` strings, and all executable code untouched.
- **Validation:** `git diff -- backend/app/main.py` verified doc-only; stale-phrase scan `0` matches; `47/47` README paths verified on disk (`0` missing); `py_compile app/main.py` exit `0`; `pytest -q -p no:cacheprovider`: `992 passed, 0 failed, 0 skipped` (`3` warnings); all `7` protected S1 hashes verified unchanged.

### 2026-12-13 — Milestone M3: Backend/Frontend Contract & Behavior Alignment (All 6/6 P1 Issues Completed)
- **Issue 1 (`ObjectiveType` drift):** Reconciled 10-value (`objectives.py`/`schemas.py`) vs 9-value (`queries.py`/`normalize.py`/`types.ts`) split by establishing canonical 11-value `ObjectiveType` `StrEnum` in `backend/app/schemas.py` (`internship`, `job`, `part_time_job`, `scholarship`, `fellowship`, `degree_program`, `research_position`, `training`, `competition`, `grant`, `other`) with `@field_validator` coercion of unknown/blank inputs to `other`; synced `analysis/objectives.py`, `analysis/profile_analyzer.py`, `discovery/queries.py` (`training`/`competition` templates), `matching/normalize.py` (`COMPATIBLE_TYPES`, keywords, claim/theme inference), and `frontend/src/api/types.ts`; added tests in `test_objectives.py`, `test_queries_objectives.py`, `test_selection_matching_dq5.py`, and `contract.test.ts`.
- **Issue 2 (`OpportunityMatch.objective_ids`):** Added `objective_ids: string[]` to `OpportunityMatch` in `frontend/src/api/types.ts` and added `match.json` (`MATCH_RESPONSE`, `MATCH_RANKING_ITEM`, `OPPORTUNITY_MATCH`) + empty/populated `objective_ids` tests to `frontend/src/api/contract.test.ts`.
- **Issue 3 (Incorrect `"fully funded"` classification):** Restricted `intent.funding_requirement` `"fully funded"` injection in `discovery/queries.py` to `(scholarship, fellowship, degree_program, grant)`; extended `RequirementMatcher.funding` (`matching/matcher.py`) `NOT_APPLICABLE` to `"internship"` alongside `job`/`part_time_job` and tightened full-funding regex; blocked `NOT_APPLICABLE` rows from becoming scholarship-funded in `scoring.py:funding_fit_of` and `reporting/generator.py:_funding`; added tests in `test_queries_objectives.py` and `test_selection_matching_dq5.py`.
- **Issue 4 (`ClaimCategory` & compensation validation):** Added `OPPORTUNITY_TYPE` and `COMPENSATION` to `ClaimCategory` (`schemas.py` and `frontend/src/api/types.ts`); guarded `_claim` / `merge_claim_sets` against unknown legacy `c.field` values; fixed `matching/matcher.py` (`"paid" in "unpaid"` dead-code substring bug + removed unverified `v.candidate.raw_details`) so paid/unpaid contradiction/confirmation uses verified claims only; added tests in `test_verification_claims.py`, `test_selection_matching_dq5.py`, and `contract.test.ts`.
- **Issue 5 (Scoring weight normalization — finalized):** Confirmed `confidence_score` represents percentage share of total weighted dimensions with known values across all 9 dimensions (`TOTAL_WEIGHT = sum(WEIGHTS.values()) = 105`), preserved all 9 weights unchanged, implemented `round(100 * known_weight / TOTAL_WEIGHT)` across both `score_dimensions()` branches in `backend/app/matching/scoring.py`, updated `docs/ARCHITECTURE.md`, added regression tests (`100` when all known, `0` when none known, normalized partial cases, unchanged relative compatibility) in `backend/tests/test_matching_2d.py`, and regenerated `frontend/src/test/fixtures/api/match.json` and `report.json` via `BEYOND_WRITE_FIXTURES=1` (`20 -> 19` confidence score).
- **Issue 6 (Timeout alignment):** Raised `TIMEOUTS_MS.profile` and `TIMEOUTS_MS.chat` in `frontend/src/api/endpoints.ts` from `90_000` to `195_000` (`180s` `GroqProvider` socket timeout + `15s` margin) while keeping `discover` (`1_020_000`), `verify` (`120_000`), and `default` (`15_000`); updated `client.ts` to handle already-aborted `AbortSignal`s before `fetch`; added slow-request/timeout/abort/no-duplicate tests in `client.test.ts`, `contract.test.ts`, and `pipeline.test.ts`.
- **Landing-page exploration filters (`frontend/src/LandingPage.tsx`, `frontend/src/LandingPage.test.tsx`):** Replaced the three static `<select>` + detached chevron controls (`Interest or field`, `Study level`, `Location`) with accessible custom `FilterDropdown` controls (`aria-haspopup="listbox"`, `aria-expanded`, `cursor-pointer`, `overflow-visible` container hierarchy, single-open coordination, chevron click/toggle, `mousedown`/`touchstart`/`focusin` outside dismissal, full keyboard navigation via `ArrowDown`/`ArrowUp`/`Home`/`End`/`Enter`/`Escape`/`Tab`, and mobile right-edge alignment below `561px`) while preserving the approved visual design, palette, typography, dimensions, and copy; connected all three dropdowns and the `"What would you like to explore?"` search input to `[data-name="Example results"]` (`Scholarship`, `Internship`, `Training program`) with preserved 3-column desktop card width and an honest `Clear filters` empty state (noting live discovery remains session-only via `/start`, with no public catalog search endpoint); added `4` unit/interaction regression tests in `LandingPage.test.tsx`.
- **Validation & Protected Constraints:** Backend `pytest -q -p no:cacheprovider`: `992 passed, 0 failed, 0 skipped` (3 warnings); frontend `npx tsc --noEmit`: exit `0`; `pnpm test`: `237 passed, 0 failed, 0 skipped` (`13` files, `4` tests in `LandingPage.test.tsx`); `vite build`: exit `0` (`47` modules); live browser check at `http://127.0.0.1:8443/` (`1440×900` desktop & `375×812` mobile) confirmed chevron clicks, single-open switching, keyboard navigation, outside close, filtered `354.93px` card width preservation, empty state + `Clear filters`, unclipped mobile dropdown bounds (`left: 21.85–186.80px`, `right: 173.20–335.20px`), and `0` console/network errors. Zero Git write ops performed; all 7 protected S1 files & approved form/layout designs untouched.

### 2026-12-13 — Milestone M2.5 Execution: 39 Commits and 6 Pushes Verified on GitHub (`release/phase2b-integration`)
- **Authorization:** Executed under the explicit one-time M2.5 authorization (now expired; user resumes sole Git control for M3+).
- **Backup & Branch Prep:** Verified `beyond-m25-backup-20261213-154340` (`git-history.bundle` okay with 36 refs; `161/161` copied files SHA-256 verified, `0` mismatches). Resolved PS 5.1 TLS failure (`schannel: SEC_E_UNTRUSTED_ROOT`) without disabling TLS or editing disk Git config by invoking Git with process-scoped `GIT_CONFIG_COUNT=1` / `http.sslBackend=openssl` honoring `GIT_SSL_CAINFO`. Fixed two minor PS 5.1 script issues in scratch `m25_scripts/` (`01-sync-and-branch-check.ps1` `ConvertFrom-Json` array unwrapping; `_common.ps1` `[AllowEmptyString()]` on `$ExpectedPrevMsg`). Passed `PreSwitch` (`Collisions=0`), fetched `origin --prune`, created `release/phase2b-integration` from `origin/main` (`3cbbe07`), and passed `PostSwitch` (`161/161` statuses, paths & hashes intact).
- **Published Pushes (`39` commits, `160` files):**
  - **Push 1 (`C1–C6`, `15` files):** `62fe579e61b02b7c12b5bea384634ae9cf4c44e9` — `pip check` exit 0, `py_compile` exit 0, `pytest-push1` `174 passed, 0 failed, 0 skipped`.
  - **Push 2 (`C7–C15`, `34` files):** `c86438faa2ae4d07c50013f4bac05777c642ae1c` — `py_compile` exit 0, `pytest-push2` `391 passed, 0 failed, 0 skipped`.
  - **Push 3 (`C16–C22`, `40` files):** `b335d773b1fbe6ba4ccfb45d2c84b2032c95f949` — `pytest-full` `973 passed, 0 failed, 0 skipped`; `5/5` `test_advisor_concurrency.py` runs passed.
  - **Push 4 (`C23–C27`, `26` files):** `320fdd362583ffe3bf297262ad722aeb515b377e` — `tsc` exit 0, `vitest-push4` `12 files / 224 tests passed`, `vite build` exit 0.
  - **Push 5 (`C28–C38`, `35` files incl. 4 `.woff2` via Git LFS):** `48382db6209b20aa3ce41ba45ec439c338f3b558` — `tsc` exit 0, `vitest-full` `224 passed`, `vite build` exit 0, hygiene scan `0` matches across `197` files.
  - **Push 6 (`C39`, `10` files):** `b4a2f77e415f4b166d87d1b5ae35bdbe9d1d55eb` — doc hygiene scan clean, `pytest-final` `973 passed, 0 failed, 0 skipped`, `tsc-final` exit 0, `vitest-final` `224 passed`, `vite-build-final` exit 0.
- **Post-Push 6 Verification & Remaining Local State:** Verified `39` commits (`b7132e3`..`b4a2f77`), `160` published files (`backend/requirements.txt` absent), remote `origin/release/phase2b-integration == b4a2f77e415f4b166d87d1b5ae35bdbe9d1d55eb`, all 7 S1 SHA-256 baselines intact (`backend/requirements.txt` `138BB251…E7AF`), and working tree contained ONLY ` M backend/requirements.txt`. Closeout tracking edits (`docs/GIT_RECOVERY_PLAN.md`, `docs/PROJECT_STATUS.md`, `docs/EXECUTION_LOG.md`) remain local-only under revoked Git write authorization.

### 2026-12-13 — Milestone M2.5: Corrected Git recovery package (Part A read-only scripts + Part B 39-commit / 6-push manual guide)
- **Scope:** Corrected M2.5 package separating Part A strictly read-only audit/backup/verification scripts (zero Git write/fetch/branch/commit/push calls inside scripts) from Part B explicit manual Git execution instructions.
- **Inventory & Protected Rules:** `161` live entries verified (`56 M`, `105 ??`, `0` staged): `160` files organized cleanly across `C1–C39` in `6` sequential pushes on `release/phase2b-integration` (`6 + 9 + 7 + 5 + 11 + 1 = 39` commits), while protected `backend/requirements.txt` (`138BB251…E7AF`) remains excluded and local-only unless explicitly authorized; all 7 S1 protected SHA-256 baselines verified.
- **Technical fixes in Part A scripts:** Concurrent stdout/stderr NUL capture (`Invoke-ProcessCaptured`), PS 5.1 exit-code & UTF-8 log persistence (`Invoke-LoggedCheck` without `--noconftest` or `Tee-Object` exit quirks), strict pytest failure/error/skip/xfail checks, Vitest `Test Files` + `Tests` failure/skip checks, exact + case-insensitive prefix branch collision detection, read-only failure diagnostic snapshots (`Write-ReadOnlyDiagnosticReport`), and explicit backup scope/exclusion manifest.
- **Phase status:** M2 Complete; M2.5 corrected and ready for manual execution; M3 paused until M2.5 completes and is verified on GitHub.

### 2026-12-13 — Milestone M2: P0 reliability fixes (DQ9 reporting & Advisor isolation/compaction/guard) — COMPLETED
- **Multi-agent execution:** Orchestrated 4 investigation subagents (`Agent A–D`), 4 disjoint implementation/hardening runs (`DQ9 Reporting Implementer`, `Advisor Concurrency Implementer`, `Context Compaction Implementer`, `Advisor Guard Implementer`), and independent QA verification + re-verification (`Agent D`).
- **Files modified / created (7 total in `backend/`, zero S1 protected files touched, zero frontend/Git/Groq operations):**
  - Modified `backend/tools/dq9_report.py`: fixed `OpportunityNextSteps.name` extraction (replacing `opportunity_name`), added `is_strong_priority_label()` recognizing `"high-priority"`, `"high "`, `"strong fit"`, `"future-cycle preparation target"`, and `"future-cycle preparation target (verify eligibility)"` while excluding `"future-cycle preparation target (moderate fit)"`, validated populated `candidate_id`s, and surfaced `"<missing>"` evidence cleanly.
  - Modified `backend/tests/test_dq9_three_objective_journey.py`: fixed line 254–257 schema/label mismatch and added non-empty passing, failing, real-generator, duplicate-name, and malformed/empty edge tests (`41 passed`).
  - Modified `backend/app/advisor/chat.py`: removed `self._current_context = context` mutation in `AdvisorService.chat()`, passed explicit `context` to `_parse()` (preserving optional fallback for legacy unit tests), extended guard scans across `answer`, `key_considerations`, `facts_used`, `uncertainties`, `next_steps`, and `disclaimer`, improved `_split_sentences()` (`\r?\n`, `;`, abbreviation/decimal safety), handled lowercase-connector + numeric capitalized phrases with bare-degree protection, tightened `_is_allowed_phrase()` to exact/possessive (no arbitrary prefix whitelisting), enforced `\b` ID word boundaries, made URL matching case-insensitive + backtick-safe, and removed `"verified"` from `_NEGATIVE_QUALIFIER`.
  - Modified `backend/app/advisor/context.py`: replaced raw string slicing with 5-stage deterministic compaction preserving single-line `<= 14_000` JSON, `report_2e.entries`, and `recommendation_buckets` (trimming oversized bucket lists in Stage 5 before `_bound_strings`).
  - Created `backend/tests/test_advisor_concurrency.py` (5 concurrency/interleaving/barrier regression tests), `backend/tests/test_advisor_context_compaction.py` (7 dense/conflicting/pathological compaction tests), and `backend/tests/test_advisor_guard_fields.py` (guard field, sentence-splitting, connector, `\b`, and QA-regression tests).
- **Test evidence (from `backend/`, `PYTHONDONTWRITEBYTECODE=1`):**
  - Targeted 9-file M2 suite: `pytest tests/test_dq9_three_objective_journey.py tests/test_advisor_concurrency.py tests/test_advisor_context_compaction.py tests/test_advisor_guard_fields.py tests/test_dq7_review_fixes.py tests/test_advisor_discovery_context.py tests/test_advisor_2g.py tests/test_dq8_fallback.py tests/test_contract_fixtures.py -q -p no:cacheprovider` -> **217 passed, 3 deprecation warnings** (2.57s; Agent D re-verified 217 passed, 2.78s).
  - Concurrency stress repeatability: `test_advisor_concurrency.py` **5/5 consecutive runs passed**.
  - Full backend suite: `pytest -q -p no:cacheprovider` -> **973 passed, 0 failed, 3 deprecation warnings** (24.44s).
- **Remaining M2 risks / notes:** None blocking M2; live Groq advisor wording and real `dq9_report.py` output remain verified only after M5 authorization.
- **Next:** Await user review/authorization for `M1` (`S4-6`, `D5`, `S5-2`, `DQ9`) and `M3` (P1 contract/weights/timeout alignment).

### 2026-12-13 — Recovery audit, master roadmap, and Git recovery plan
- Multi-agent read-only recovery audit and roadmap reconciliation completed across 5 parallel subagents (Product Vision & Requirements, Implementation & Architecture, Git Recovery & Change Organization, QA & Release Readiness, Documentation & Roadmap Consistency).
- Verified checks on 2026-12-13: backend `pytest` **873 passed, 0 failed** (3 deprecation warnings, 45.67s); frontend `npx tsc --noEmit` **exit 0**; `pnpm test` (`vitest run`) **12 files / 224 passed, 0 failed** (32.57s); `npx vite build --outDir <scratch>` **exit 0** (47 modules, 1.33s, `585.35 kB` JS chunk warning); secret and `static.figma.com` scan **0 matches**.
- Confirmed defects/divergences documented in `docs/PROJECT_STATUS.md` and `docs/PROJECT_ROADMAP.md` (Milestones M2–M3):
  - `backend/tools/dq9_report.py:77-80` & `backend/tests/test_dq9_three_objective_journey.py:254-257` read `s.get("opportunity_name")` instead of `OpportunityNextSteps.name` and check only `priority_label.startswith("high")` (masked in simulated tests because `opportunity_next_steps` was empty).
  - `backend/app/advisor/chat.py:302` mutates `self._current_context` on the singleton `advisor_service` (cross-session concurrency race) and scans only `parsed.answer` with fragile sentence splitting / lowercase-connector regex gaps; `backend/app/advisor/context.py:265` raw-slices JSON at `14_000` chars (`JSONDecodeError` silently empties guard sets).
  - `ObjectiveType` divergence (`training`/`competition` vs `grant`), missing `OpportunityMatch.objective_ids` in `frontend/src/api/types.ts`, `queries.py:213-214` injecting `"fully funded"` onto jobs/internships, `ClaimCategory` missing `opportunity_type`/`compensation` while `matcher.py:506` scans `raw_details`, `scoring.py` `WEIGHTS` summing to `105`, and client `90s` vs `GroqProvider` `180s` timeout mismatch.
- Docs created/synchronized (zero code/UI/protected-file/Git-write changes): new `docs/PROJECT_STATUS.md`, `docs/PROJECT_ROADMAP.md`, `docs/GIT_RECOVERY_PLAN.md`; synchronized `docs/EXECUTION_PLAN.md` (header, §2, §3, §4, DQ/S4 summary) and `docs/EXECUTION_LOG.md` (this entry; all historical entries preserved untouched).
- Next: User reviews `S4-6` gallery and `RELEASE_READINESS.md` §1 decisions (`M1`), while `M2`–`M3` defect fixes and `M4` Git commit/PR preparation proceed cleanly.

### 2026-11-29 — S4-6 visual review prepared; layout fixes; transitive dependency lock
- Gallery outside the repository: `C:/Users/Tania/Desktop/beyond-visual-review/` — `index.html` (by route, three sizes, both states, status badges), `compare.html` (native pixels), `contact-sheet.png`, `before-fixes/`, `manifest.json` (SHA-256), `REPORT.md`. Built with Node and headless Chromium only, no new dependency.
- Captures were outdated (taken before the `scout.tsx` change); regenerated from the current tree. All 66 unique captures inspected by eye before the fixes; changed captures re-inspected after.
- Fixes (frontend class changes only, LF): D1 report tabs wrapped into 3 rows with large gaps on mobile -> `gap-x-4 gap-y-0 lg:gap-x-[32px]` (8 screens); D2 `/guide` CTA text squeezed on mobile -> `min-w-[160px]`; D3 `/start` tablet form column ~155 px -> `flex-col lg:flex-row`; D4 `/review`, `/edit-inputs`, `/recover` side column capped at 340 px when stacked -> `lg:max-w-[340px]`; D5 header logo touching edges at 768 px -> `py-4 lg:py-0 gap-y-3` (12 screens). Desktop captures byte-identical before/after (24/24).
- Open for the user (not changed): internal field names in opportunity cards and details; action-plan 'Verify before relying on it' formatting and wording; duplicate 'Back to your opportunities' button; `/recover` empty-state wording.
- Dependencies: fastapi 0.142.2 requires `starlette>=0.46.0` with no upper bound, so clean installs drifted (starlette 1.10.0, anyio 4.16.0). New `backend/constraints.txt` = `pip freeze` of the tested venv; `requirements-dev.txt` applies it (`-c`); production installs with `-c constraints.txt`. Clean prod venv resolves starlette 1.7.0 / anyio 4.15.1, no pytest, `/health` 200, `/api/status` 200, `POST /api/session` 201; clean dev venv `pip freeze` equals the tested venv; 873 passed. `requirements.txt` unchanged.
- Checks: backend 873 passed; frontend 224 passed, `tsc` clean, build OK; 72/72 responsive pages OK with fonts loaded; cursor check 0 failures; S1 hashes unchanged since the approved pinning.

### 2026-11-29 — Release-readiness verification
- Inventory: 154 files (56 M, 98 ??, 0 staged) mapped to work packages in `RELEASE_READINESS.md` Appendix A; 13 created and 20 modified on 2026-11-29.
- Line endings: no mixed files; `git diff --numstat` equals `--ignore-cr-at-eol` per file. The 15 contract fixtures were rewritten as CRLF by the generator on Windows; `tests/test_contract_fixtures.py` now writes with `newline="
"` and the fixtures are LF; only `advisor_chat`, `match`, `report` differ in content from this morning.
- Dependencies: clean production venv from `requirements.txt` installs without pytest, `pip check` clean, uvicorn serves `/health`, `/api/status`, `POST /api/session` (placeholder key, no Groq call). Clean dev venv: 873 passed. Transitive versions drift (starlette 1.10.0, anyio 4.16.0 vs tested 1.7.0, 4.15.1): decision 5.
- Frontend reproducibility: clean copy, `pnpm install --frozen-lockfile`, `tsc`, 224 tests, build OK; sub-path build (`FIGMA_PUBLIC_URL=/beyond`) prefixes font URLs. Fonts: 631 Inter class strings checked, no family/weight mismatch (no synthetic bold).
- DQ7 regression found and fixed: the A1 narrowing let invented targets pass with strong target language ("Your best option is Google Summer of Code", "The Rhodes Trust is your strongest application target"). `backend/app/advisor/chat.py` treats unknown capitalised phrases as suspect whenever strong target language is present; 3 cases added to `tests/test_dq7_review_fixes.py` (19 tests). Residual, documented as decision 6: "Focus on <unknown name>" and one-word names.
- Checks: backend 873 passed (project venv and clean venv); frontend unchanged since the last full run (224 passed).
- Next: the user's decisions (`RELEASE_READINESS.md` §1).

### 2026-11-29 — User decisions applied: DQ7 fixes, card wording, fonts, pinned requirements; pointer cursor
- DQ7 A1–A3 (`backend/app/advisor/chat.py`): unknown capitalised phrases count as unrecognised opportunities only with an opportunity/institution noun or after apply to/for, enrol in, register for, go with/for (this also blocks "go with Google Summer of Code", which passed before); the fallback names the recommended actionable targets when they exist and keeps the "no current application recommendation" sentence otherwise; no internal field names in the fallback. Five existing assertions on the old fallback wording were updated (guard still fires, excluded/unknown items still absent); 16 new tests in `tests/test_dq7_review_fixes.py`.
- W1/W2 (`matching/matcher.py`, `reporting/generator.py`): rationale starts "Fits because" (or "Weak current fit:"), never "Strong fit because"; alignment text reads "this is a scholarship, which matches your scholarship goal"; objective ids removed from user-facing text, including the Detail "Emphasize" tips (`o1: scholarship`), kept in evidence_ids/objective_ids. Contract fixtures regenerated (`advisor_chat`, `match`, `report`: values only).
- Fonts: Inter 4.001 (variable) and Lora 3.008 Italic, latin + latin-ext WOFF2 from Google Fonts, OFL files from google/fonts, in `frontend/public/fonts/`; metadata read from the files; `src/index.css` @font-face sources replaced, family names unchanged; no `static.figma.com` left in source or bundle. With the real fonts, Scout's score line overflowed at 375 px (391/375); fixed with `whitespace-normal sm:whitespace-nowrap` in `screens/parts/scout.tsx`; 72/72 pages OK, 71 screenshots identical to the first font pass.
- Requirements: `backend/requirements.txt` pinned (fastapi 0.142.2, uvicorn 0.54.0, pydantic 2.13.5, httpx 0.28.1, python-dotenv 1.2.4, dnspython 2.9.2); pytest 9.1.1 moved to new `backend/requirements-dev.txt`. Installed versions match. New S1 baseline for `requirements.txt`: 138bb251…e7af (other six S1 hashes unchanged).
- Pointer cursor (user request): before the fix, `p[role=link][data-nav]` (header links), `div[data-name="Report tab"][role=link][data-nav]`, `div[data-name="Action"][role=button]` (End session) and `div[data-name="Action"][role=link][data-nav]` showed the default cursor. `src/index.css` (@layer base) now gives `pointer` to button, a, [role=button|link|tab], [data-nav], summary, label[for], select; `not-allowed` to disabled controls; `text` to text fields. New `frontend/scripts/check-cursor.mjs` (CDP, no dependency) finds clickable elements by selector and by React onClick (delegation and stopPropagation containers excluded) and fails on any non-pointer element or child: 104 pages (13 routes × desktop/mobile × light/dark × empty/data), 1,048 checks, 0 failures (1,008 pointer, 40 disabled not-allowed, 76 text fields).
- Line endings: earlier CR counts in this log were wrong (the count method matched every line). Measured by bytes, 11 files touched today were CRLF in the working copy and `matching/matcher.py` had mixed endings from today's edit; all touched files are now LF, UTF-8 without BOM, content identical.
- Not done: `ruff` is not installed or configured in this repository (not added: no new dependency); `commit-plan.md` does not exist here, so no commit 6 was added. Proposed commit title: `fix(ui): show pointer cursor on clickable elements`.
- Checks: backend 870 passed; frontend 224 passed; `tsc` exit 0; `pnpm build` OK (fonts and licences in `dist/fonts/`); bundle scan clean.

### 2026-11-29 — Release preparation: S4-3/4/5 completed, session_ended fix, DQ9 simulated journey, DQ7 review pack, S5 checklist
- Frontend fix (spec §8.1: stale_generation, session_ended and operation_in_progress are retried after reloading the state): `frontend/src/session/pipeline.ts` now reloads with GETs after 409 `session_ended` as well as `stale_generation`, in the pipeline, the advisor chat and the per-candidate retry; a 404 on that reload shows the session-lost state with drafts and the unsent chat message kept. Before, a session ended in another tab during a run left the stage error on screen. `operation_in_progress` keeps its message ("This session is busy in another tab", spec §6) without a reload. Tests: 5 new in `pipeline.test.ts`.
- S4-3/S4-4/S4-5 in a real browser (scratchpad harness: real app, fake providers, injected error envelopes, real lease and slots, outbound network refused): 21/21 scenarios, S4-5 repeated 5 × 4/4, idle expiry 1/1. One scenario first failed because the fake search did not hold the real search slot (harness defect, not app); fixed in the harness. All three tasks `COMPLETED`.
- DQ9 simulated part: new `backend/tests/test_dq9_three_objective_journey.py` (9 tests: objectives, query coverage, wrong-type exclusion and count, per-objective selection, report, plan, advisor context, evidence tool) and a three-objective browser journey (8/8). Found that `grant` is compatible with `scholarship` by the approved table (not a defect). New read-only tool `backend/tools/dq9_report.py` (+ `__init__.py`): loopback GETs only, no Groq. Real run still needs authorization.
- DQ7 review pack (`docs/RELEASE_READINESS.md` §2), measured locally without an LLM: the guard replaces general advice that contains a capitalised phrase and an action word; its fallback says no recommendation can be made even when one exists; it shows internal identifiers. DQ5 card wording seen in the browser: "Strong fit because" on weak matches, objective IDs (`o2`) shown. Proposals only; no change made.
- S5 preparation (§4): deployment checklist, fonts comparison (recommend self-hosting; `frontend/public/fonts/` exists and is empty), unpinned `requirements.txt` (protected file, versions listed), `detail.reason` exposure judged low risk, proxy timeout bound computed (discover up to about 16.5 min worst case). S5-1 `COMPLETED` (preparation). Publication: one PR from a new branch (§5).
- Files: `frontend/src/session/pipeline.ts`, `frontend/src/session/pipeline.test.ts`, `backend/tests/test_dq9_three_objective_journey.py`, `backend/tools/__init__.py`, `backend/tools/dq9_report.py`, `docs/RELEASE_READINESS.md`, `docs/EXECUTION_PLAN.md`, this log.
- Checks: backend 853 passed (844 + 9); frontend 224 passed (219 + 5); `tsc` exit 0; `pnpm build` OK; S1 hashes match; bundle scan clean. Known tooling quirk: `pnpm exec vitest run <file>` fails in `src/test/setup.ts`; `pnpm test` is the supported command.
- Next: the user's decisions (`RELEASE_READINESS.md` §1).

### 2026-11-29 — S4-6 `/mission` Next-step card fixed (user-authorized); responsive corrections stopped
- `frontend/src/screens/18376.tsx` (Next step › Invitation): `min-w-0` → `min-w-[160px]`. Measured before: text column 92 px at 375, 180 px at 768, 692 px at 1280. 160 px is above 92 (forces the wrap on phones) and below 180 (tablet unchanged); the shared `NextStep` uses 240 px, which would have moved a button to a new line at 768.
- `/mission` re-measured, empty and with data: 375 px text 287 px (full width), both buttons stacked below; 768 and 1280 px geometry and screenshots byte-identical to before.
- Checks: `tsc` exit 0; `pnpm test` 219 passed; `pnpm build` OK. Full 72-page audit: 72/72 OK (0 page overflow, 0 clipped, 0 crushed text, 0 JS errors, 0 failed requests, 0 HTTP ≥ 400; only the two Figma font requests blocked; 0 outbound attempts from the backend). Versus the previous pass, 70/72 screenshots byte-identical; only `/mission` at 375 px changed.
- S4-6 remains `NOT VERIFIED` (`NEEDS_REVIEW`): automated checks pass, the user's visual review is still required. Responsive corrections stopped at the user's request.

### 2026-11-29 — S4-6 anomalies 1 and 2 fixed (user-authorized); `NEEDS_REVIEW`
- Anomaly 1: `frontend/src/screens/parts/profile.tsx`, `detail.tsx`, `plan.tsx` now wrap `<Contents>` in `shrink-0 w-full lg:w-[252px]`, the wrapper `parts/scout.tsx` already uses. Below 1024 px the contents column sits above a full-width report body; at 1280 px the layout is unchanged.
- Anomaly 2: `frontend/src/ui/report.tsx` `Summary` eyebrow `whitespace-nowrap` → `whitespace-normal` (shared component; shorter eyebrows render identically, verified byte-identical on Scout).
- Checks: `tsc` exit 0; `pnpm test` 219 passed; `pnpm build` OK. Re-ran the 72-page audit (now also checks contents/body position and crushed text): 0 page overflow, 0 clipped content on all 72 pages. Body widths with data: 343 px at 375 (stacked), 608 px at 768 (stacked), 804 px beside the 252 px contents at 1280. Before/after: 66/72 screenshots byte-identical (every 1280 px capture, every empty state, every other route); only the 6 targeted captures changed.
- New pre-existing finding, not fixed: `/mission` (`screens/18376.tsx`, "Next step" card) at 375 px, the "Not sure what to tackle first?" text column is squeezed to 92 px beside its button (same `flex-[1_0_0] min-w-0` pattern). Screenshot unchanged by this fix.
- S4-6 stays `NOT VERIFIED`: needs the user's visual review of all screens (fallback font used; Figma fonts blocked).

### 2026-11-29 — S4-6 automated horizontal-overflow check (technical only, not a visual approval)
- Harness (scratchpad only, no repo change): real backend with `tests/fakes.py` providers, limiter disabled at runtime, every non-loopback socket refused (0 attempts logged); Vite on 127.0.0.1; chrome-headless-shell driven over CDP with Node's built-in WebSocket (no dependency installed). 12 routes × 375×812 / 768×1024 / 1280×800 × empty and seeded-session states = 72 pages, 72 screenshots. No JS exception, no failed request, no HTTP ≥ 400. Only blocked requests: the `static.figma.com` Inter/Lora fonts (fallback font used for measurement).
- No page scrolls horizontally. 68/72 OK.
- Defect (real, layout): 375 px with data, `/profile`, `/opportunity`, `/action-plan` — the 252 px contents column stays beside the report body, which shrinks to 75 px (one letter per line). Cause: `parts/profile.tsx`, `parts/detail.tsx`, `parts/plan.tsx` render `<Contents>` without the `w-full lg:w-[252px]` wrapper that `parts/scout.tsx` uses, and the body is `flex-[1_0_0] min-w-0`, so `flex-wrap` never wraps. Not fixed (awaiting the user's authorization).
- Presentation (needs visual review): `/action-plan` Summary eyebrow "FIRST CLARITY. THEN EVIDENCE. THEN APPLICATIONS." is `whitespace-nowrap` + clipped at 768 px and 375 px.
- S4-6 stays `NOT VERIFIED` until the defect is fixed and the user reviews the screenshots.

### 2026-11-29 — Takeover audit and repository reconciliation
- Git: HEAD `9d8375c` is contained in `origin/main` (`3cbbe07`, merge of PR #19); `git diff HEAD origin/main` is empty. Local `main` (`5b35277`) is behind `origin/main`. Working tree: 140 files, 55 modified + 85 untracked, nothing staged. All S1, S2, S3 (B1–B8, F1–F14, R1–R4), DQ1–DQ8 and S4 work is in this uncommitted set. No `.env` present; ignored paths (`.venv`, `node_modules`, `dist`, `__pycache__`) correctly excluded; the only `gsk_…` string is a fake key in a redaction test; built bundle contains no key.
- Unlogged work found (repository trusted over the log): (1) 2026-11-26 19:00 — `backend/app/advisor/chat.py` and `backend/tests/test_advisor_discovery_context.py` changed (URL-guard and adversarial G/H tests), explaining 844 vs the logged 836 tests; DQ7 stays `NEEDS_REVIEW`. (2) 2026-11-28 — all 12 `frontend/src/screens/*.tsx` and the 8 `screens/parts/*.tsx` rewritten in one batch with responsive classes (131 `min-w-0`, 230 `flex-wrap`; none at HEAD; `index.css` unchanged). No log entry, no measurements, no screenshots were recorded for it, so S4-6 stays `NOT VERIFIED`.
- S1 SHA-256 baseline (first time values are written down): `app/net/__init__.py` e3b0c442…b855 (empty file), `app/net/safe_http.py` f58ed18a…203c, `tests/test_safe_http.py` 4dd74970…aa23, `app/verification/fetcher.py` ae155d2c…5c3c, `app/discovery/ofy.py` aad11cc1…b195, `requirements.txt` a923c053…0c00, `tests/test_verification_sources.py` 2e34d62e…13ef.
- S4-5: added 2 tests to `frontend/src/session/pipeline.test.ts` for 409 `operation_in_progress` (second tab): discover fails without retry or GET reload, keeps session and drafts; a deterministic stage retries once after 5 s then reports. Current behavior, no code change. Real-browser second-tab UI still not exercised.
- Plan corrected: S4-3 row now records the timed TTL expiry already logged on 2026-11-25; S4-5 and S4-7 rows updated.
- Results: backend 844 passed; frontend 219 passed; `tsc` clean; `pnpm build` OK (chunk-size warning only).
- Next: user decisions — DQ7 wording review, S4-6 visual review of the 2026-11-28 responsive batch, DQ9 Groq run authorization, D5 hosting; S5-2 needs a Linux environment.

### 2026-11-25 — DQ7 adversarial excluded-reference hardening: implemented and tested
- `backend/app/advisor/chat.py` now treats any non-recommended candidate sentence without an explicit lower-fit qualifier as unsafe, and any non-allowed URL as unsafe. This closes ID-only factual claims and unknown-phrase bypasses.
- `backend/app/advisor/context.py` now exposes `source_url` in report entries so allowed URLs are known.
- Focused advisor tests 66 passed; full backend suite **836 passed, 0 failed**; 7 protected S1 hashes match.
- DQ7 remains `NEEDS_REVIEW`; DQ9 remains blocked. No S5 work started.

### 2026-11-25 — DQ7 Option D deterministic recommendation enforcement: implemented and tested
- `backend/app/advisor/context.py` now emits deterministic buckets: `recommended_application_target_ids`, `strong_non_actionable_ids`, `lower_fit_ids`, `excluded_or_unavailable_ids`, plus nested `recommendation_buckets`.
- `backend/app/advisor/chat.py` now enforces that no lower-fit or excluded ID can be returned as a current recommendation, including prose containing recommendation claims. Contradictory responses are replaced by a deterministic safe fallback.
- `backend/app/main.py` passes `recommended_ids` from report entries.
- `backend/tests/test_advisor_discovery_context.py` adds 8 Option D tests, including exact DQ9 case-3 reconstruction.
- Verification: focused advisor tests 66 passed; full backend suite **836 passed, 0 failed**; frontend 217 passed; `tsc` clean; `pnpm build` OK; 7 protected S1 hashes match.
- DQ7 remains `NEEDS_REVIEW`; DQ9 remains blocked until real Groq validation. No S5 work started.

### 2026-11-25 — DQ7 prompt precision corrections: implemented and tested
- Added exact recommendation-authority rule: recommendation status comes exclusively from `priority_label`; scores, rationale and `actionability_status` cannot override it.
- Added handling for all four actionability statuses: `actionable` is a current application recommendation, `expired_prep_target` is future-cycle preparation, `conflicting_dates` requires date verification, `unknown_timing` requires timing verification.
- Added curated-fallback disclosure rule and `actionability_status` to `_report_block`.
- Added 8 focused regression tests in `backend/tests/test_advisor_discovery_context.py`.
- Verification: focused advisor tests 48 passed; full backend suite **810 passed, 0 failed**; 7 protected S1 hashes match.
- DQ7 remains `NEEDS_REVIEW`; DQ9 remains blocked; no S5 work started.

### 2026-11-25 — DQ7 advisor wording precision implemented; tests expanded
- Advisor prompt and context refined without changing matching, scoring, discovery, or report behavior.
- `backend/app/advisor/chat.py` now makes recommendation status derive exclusively from `priority_label`, handles fallback disclosure, expired targets, incomplete discovery, and wrong-type exclusion.
- `backend/app/advisor/context.py` adds `objectives_without_strong_target` and exposes entry `origin`, `objective_ids`, and `alignment`.
- Tests expanded in `backend/tests/test_advisor_discovery_context.py` for strong actionable vs non-actionable, lower-fit handling, incomplete discovery, objective-level no-strong-target derivation, missing/unknown classification, curated fallback, and prompt safety/strict JSON.
- Verification: full backend suite **817 passed, 0 failed**; frontend 217 passed; `tsc` clean; `pnpm build` OK; 7 S1 hashes match.
- DQ7 remains `NEEDS_REVIEW`; DQ9 real-provider validation remains blocked.


### 2026-11-25 — S4 completion: TTL expiry, error states, stale generation, wrong-type fix confirmed
- S4-1/S4-2 remain PASS (recorded earlier): full browser journey, reload via GETs, direct route empty state, Edit→regenerate with confirmation.
- S4-3 PARTIAL: TTL set to 2 s; after expiration a 404 produced the session-lost banner, no stale report, and all four draft answers remained. Server restart also produced 404 + banner. TTL expiry timed and verified; End session + Back produced a clean empty state.
- S4-4 PARTIAL: observed 429 (Retry-After 2855, UI wait text), 503 (Retry-After 30, draft preserved), 409 stale_generation, 404 session lost, and 400 empty-profile validation. Not every §8.1 code was rendered in the browser.
- S4-5 PARTIAL: real limiter produced 429/503 with wait text; 409 stale generation confirmed via API; second-tab UI and busy-slot UI not exercised.
- S4-6 NOT VERIFIED: desktop screenshot captured at `C:\Users\Tania\.cache\opencode\browser-exports\...\screenshot.jpeg`; tablet/mobile review requires the user.
- S4-7 PARTIAL: 796 backend / 217 frontend / tsc / build green, S1 hashes match; cannot pass while S4-3–6 are open.
- Defect fixed: wrong-type inference no longer lets query themes override candidate text; UI now shows 1 internship opportunity instead of 2. New regression tests passed.
- Limitations: S4-6 and DQ9 remain open; no S5 work started.
- Next: DQ7 wording review, DQ9 validation, or S4-6 visual review.

### 2026-11-25 — Targeted DQ5 remediation: opportunity-type evidence precedence fixed: COMPLETED
- Root cause: `infer_opportunity_type` checked query themes before candidate text, so an explicitly scholarship-type candidate found by an internship query was inferred as `internship`. In the S4 reproduction, the fake search attached every query theme to every candidate, exposing the defect.
- Fix: evidence precedence is now claims > explicit `candidate.opportunity_type` > candidate name/raw-details text > query themes (contextual hints only). Added `candidate_type` to all call sites in `backend/app/discovery/selection.py` and `backend/app/matching/matcher.py`.
- Tests: 7 new tests in `backend/tests/test_selection_matching_dq5.py` (explicit candidate type overrides query themes, verified-record type precedence, themes still contextual, ambiguous candidate stays non-strong, wrong-type no report/plan/advisor, exact S4 reproduction). Existing DQ5, DQ6, DQ7, DQ8, DQ3/DQ4 tests remain green.
- Verification: full backend suite **796 passed, 0 failed**; focused type/DQ5/DQ7/DQ8 94 passed; protected S1 files unchanged.
- Next: S4 validation can resume; DQ9 and S5 remain open.

### 2026-11-25 — S4 end-to-end validation (real UI + real backend, fake providers): S4-1/S4-2 PASS, rest PARTIAL/NOT VERIFIED
- Harness: real FastAPI backend (single uvicorn worker) with runtime-only fakes for analysis, search, verification and advisor; real Vite UI at `http://127.0.0.1:8443`; scenario switching via a temp file. No repo source, fixture or test files were changed; no Groq calls; servers stopped after validation. No API key was logged or exposed.
- S4-1 **PASS** — journey executed by real clicks/typing:
  - Start: filled the four inputs → Review displayed them verbatim → `POST /api/profile` 200.
  - Review → Begin analysis → progress screen → Analysis with honest "Not enough information" slots → Scout with 3 checked opportunities, Detail with evidence/unknowns → Plan with gap actions and "0 strong opportunities" → Advisor message round-trip → End session returned to landing.
  - Edit → changed "Machine Learning" to "Data Science" → review confirmation text captured ("Run a new analysis? … current results stay available until the new analysis finishes successfully") → rerun completed with 3 opportunities.
  - Complete/partial/fallback journeys: complete gave 3 live leads; partial showed "Some searches didn’t finish / Results may be incomplete"; fallback showed "Live search was unavailable… curated source and unverified" with 1 `curated_source` lead.
- S4-2 **PASS** — reload of the advisor screen issued GETs for session, analysis, report, action-plan and advisor/history and restored the chat answer. A fresh tab opening `/opportunities` showed "No opportunities yet" and no sample/Maya content.
- S4-3 **PARTIAL** — after a backend restart, the tab's stored session returned 404, the session-lost banner appeared ("no longer available… answers are still here"), no stale report was shown, and the four draft answers remained. TTL-based expiry was not timed; End session + Back produced a clean empty state.
- S4-4 **PARTIAL** — real error states observed in the UI: discover 429 with `Retry-After: 2855` and "You've reached the limit… in 48 minutes", plus "Your analysis didn’t finish" and recovery options; advisor 503 with `Retry-After: 30`, message kept in the box and "The advisor is unavailable right now. Your message wasn't lost"; stale generation 409 (`stale_generation`) when an old generation was reused after profile changed; session 404 above. Not every §8.1 error code was rendered in the browser.
- S4-5 **PARTIAL** — real limiter produced 429/503 with wait text; 409 stale-generation confirmed via API. Second-tab 409 UI and busy-slot UI were not exercised.
- S4-6 **NOT VERIFIED** — responsive phone/tablet/desktop screenshots require the user's visual review (`NEEDS_REVIEW`).
- S4-7 **PARTIAL** — regression commands below are green; cannot pass until S4-3–6 close.
- **Defect found (not fixed, outside S4 scope):** in the wrong-type scenario the scholarship candidate was selected for an internship-only profile. Runtime instrumentation (`C:\Users\Tania\AppData\Local\Temp\opencode\uat_selection.log`) shows `infer_opportunity_type` inferred `internship` for "Example Scholarship Only" because every query theme was `internship:*`; selection recorded `excluded_wrong_type = 0`, both candidates reached report entries, and `excluded_wrong_type_candidate_ids` was empty. DQ5 matching/threshold behavior must not be changed in S4, so this is reported for a decision.
- **Regression:** backend full suite 789 passed / 0 failed (exit 0) after servers were stopped; one earlier full-suite run failed only the timing-sensitive `test_snapshot_commit_cost_within_budget` under load, which passed alone (1 passed, exit 0) — documented pre-existing flakiness, not a code change. `npx tsc --noEmit` exit 0; `pnpm test` 217 passed; `pnpm build` exit 0; 7 protected S1 files SHA-256 match the DQ6 Phase 1 baseline.
- Next: decide/fix the wrong-type inference defect, complete S4-3–6, then re-run S4-7; DQ9 and S5 remain untouched.

### 2026-11-25 — DQ7 advisor discovery context and DQ8 fallback/documentation: implemented (DQ7 `NEEDS_REVIEW`, DQ8 COMPLETED)
- DQ7: `backend/app/advisor/context.py` adds a persisted-only `discovery_2b` block (status/complete, provider and fallback, queries executed with outcomes, failed categories, objectives searched/unsearched/unresolved, per-objective found/selected/verified/unchecked counts, `excluded_wrong_type` count only). Report entries now carry `origin`, `objective_ids` and alignment. `backend/app/main.py` filters verified/matches to report-entry IDs before context construction so excluded wrong-type items cannot reappear as recommendations. `backend/app/advisor/chat.py` gains the two approved rules (wrong-type exclusions are not recommendations; incomplete discovery must be reported honestly with objectives lacking a strong target) plus strong-vs-weak and expired-target wording rules. No DQ5 threshold/logic change.
- DQ8: fallback behaviour verified unchanged (trigger only on genuine unavailability, no per-objective fallback). `excluded_reason: "wrong_type"` added as an optional diagnostic field on `OpportunityCandidate` and set by selection; no UI exposure. `docs/ARCHITECTURE.md`, `backend/app/discovery/base.py` and `backend/app/schemas.py` comments corrected: curated fallback exists, `registry_booster` has no producer, 2C/2D/2F/2G are implemented.
- Tests: new `backend/tests/test_advisor_discovery_context.py` (10 cases: complete/partial/failed/fallback/legacy/strong/weak-moderate/expired/wrong-type/no-opportunities + prompt rules) and `backend/tests/test_dq8_fallback.py` (4 cases: `excluded_reason`, no fallback on partial, honest fallback labelling, origin not verified). Contract fixture normalization now zeroes volatile `duration_ms` while keeping the key. Additive `excluded_reason` propagated to frontend types/contract and `discover.json`/`verify_one.json` fixtures.
- Verification: full backend suite **789 passed, 0 failed**; focused DQ7/DQ8/advisor 38 passed; `npx tsc --noEmit` clean; `pnpm test` 217 passed; `pnpm build` OK; 7 protected S1 files byte-identical.
- Limitations: DQ7 remains `NEEDS_REVIEW` because the approved wording review and actual model wording check are DQ9 work; no real Groq run; S4/S5 untouched.
- Next: user wording review, DQ9 validation, or S4 validation.

### 2026-11-25 — DQ3 and DQ4 acceptance-criteria remediation: COMPLETED
- Audit gaps addressed (no new dependencies, no UI redesign, no DQ5/DQ6/DQ7 work):
  - DQ3: HTTP 5xx now gets one bounded 2 s retry (`backend/app/discovery/groq_search.py`); remaining planned queries after a rate limit are recorded with `status/outcome = "skipped_rate_limited"` instead of disappearing (`backend/app/discovery/base.py`); HTTP 401/403 stops the provider loop, sets `provider_unavailable` and preserves only safe `auth_error` categories; every planned query emits one safe INFO log line with generation/index/provider/theme/status/category/HTTP/candidates/tokens/retry/duration and no query text, session ID, key or raw response. `QueryRun` now carries the spec-named `retry_after_s` and `attempts` alongside `retry_count`; generation is passed from the session (`backend/app/main.py`).
  - DQ4: the search prompt now requests a fenced JSON array with the approved fields and types, objective attribution and citation markers; `OpportunityCandidate` gains optional `opportunity_type`, `objective_ids`, `location_text`, `deadline_text`, `compensation_text`, `citations`; JSON/text parsers extract and validate them, citation-only entries remain URL-less (counted in `unchecked_without_url`), and dedupe merges complementary records with unioned attribution/citations and first-non-empty text fields.
  - Tests: replaced the stale "HTTP 500 must not retry" assertion with 5xx retry/budget tests; added skipped-status, auth-stop, safe-log, objective-attribution and provenance-persistence tests; added `backend/tests/fixtures/discovery/*.txt` plus 10 new DQ4 extraction/dedupe tests and a verification-serialization test. Wrong-type exclusion and `is_strong_target` untouched.
  - API contract: additive candidate/query fields propagated to `frontend/src/api/types.ts`, `contract.test.ts` and regenerated `discover.json` / `verify_one.json` fixtures only. Protected S1 files byte-identical.
- Verification: full backend suite **776 passed, 0 failed**; focused DQ3/DQ4/DQ6/DQ5/fixture checks 142 passed (final run); contract fixtures green; `npx tsc --noEmit` clean; `pnpm test` 217 passed; `pnpm build` OK.
- Limitations: `attempts`/`retry_after_s` are new additive response fields; no real Groq run; DQ7/DQ8/DQ9/S4/S5 remain open.
- Next: DQ7 advisor context, or S4 validation.

### 2026-11-25 — DQ5 remediation: strong-target policy enforced in action plans: COMPLETED
- Problem confirmed by the read-only audit (same day): the action plan trusted all report entries, so weak/moderate opportunities with a verified current deadline received CRITICAL application-preparation actions and application metrics, contradicting their weak/moderate report labels. The approved DQ5 spec (§3.5, Q5) says only strong targets may generate application steps.
- Fix (targeted, no new thresholds, no UI change):
  - `backend/app/matching/scoring.py`: shared `is_strong_target(...)` helper centralizing the approved criteria (alignment not contradicted, eligibility not ineligible, ≥1 SUPPORTED dimension, compatibility ≥ 50, confidence ≥ 40).
  - `backend/app/reporting/generator.py`: `_priority_label` now calls the shared helper; labels unchanged.
  - `backend/app/planning/generator.py`: only strong entries produce deadline-driven application/future-cycle actions, `opportunity_next_steps`, application metrics, language prep and networking/positioning anchors; `n_priority_opportunities` counts strong targets only. Unknown/contradiction verification and remediation actions remain for every report entry. Wrong-type stays excluded upstream (2E) and is never reintroduced.
  - `backend/tests/test_planning_2f.py`: 7 new focused tests (weak+current, moderate+current, strong+current, strong+expired, wrong-type, strong-only priority count, weak/moderate-only metrics/CRITICAL).
  - `frontend/src/test/fixtures/api/action_plan.json`: regenerated from deterministic collector (values only; no shape change). All other fixtures byte-identical.
- Verification: focused set 91 passed; full backend suite **756 passed, 0 failed**; contract fixtures green; `npx tsc --noEmit` clean; `pnpm test` 217 passed; `pnpm build` OK; 7 protected S1 files SHA-256 unchanged.
- Decisions: weak and moderate entries remain visible in report entries (report retention policy unchanged); they receive verification/remediation actions but no application advice. `filter_below_threshold` remains opt-in. Strong expired targets keep future-cycle monitoring/preparation only.
- Limitations: advisor prompt wording rules remain DQ7 (NOT_STARTED); no UI change, so no visual review needed.
- Next: DQ7 advisor discovery context, or S4 validation.

### 2026-11-25 — Batch 4 (DQ6 Discovery Provenance Persistence): COMPLETED

- Phase 1 diagnostic outcome (presented to the user, approved for Phase 2):
  - Focused backend set (7 files, incl. `test_discovery_provenance`, `test_provider_errors_instrumentation`, `test_discovery_2b`, `test_reporting_2e, test_results_snapshot, test_selection_matching_dq5, test_contract_fixtures`): 95 passed, 0 failed.
  - Full backend suite: 4 failures — two stale `QueryRun.error` message assertions in `test_limits_api.py` (`"groq search 429"` / `"already spent"` vs the DQ6 sanitized categories), and two exact-equality session-summary expectations that predated the additive provenance contract in `test_selection.py` / `test_session_lifecycle.py`.
  - Frontend: `npx tsc --noEmit` clean (exit 0), `pnpm test -- src/api/contract.test.ts` 22/22, full `pnpm test` 214/214, `pnpm build` OK.
  - Protected S1 files: all 7 SHA-256 byte-identical.
  - Gap found: `frontend/src/session/state.ts` restored `fallback_used`, `slot_busy`, `shared_budget_exhausted` and `degraded_reason` as hardcoded `false`/`""` and dropped `query_runs`/objectives/limitations.
- Phase 2 (minimal repairs, per the approved plan):
  - B1: `backend/tests/test_limits_api.py` — the two stale assertions now check the structured DQ6 fields `error_category == "rate_limited"` (with `http_status == 429`) and `error_category == "shared_budget_exhausted"` (with `http_status is None`). No application code changed; raw provider messages and secrets stay out of persisted state.
  - B2: `backend/tests/test_selection.py` and `backend/tests/test_session_lifecycle.py` — updated to the additive session-summary contract (legacy sessions keep explicit `null`s).
  - B3: `frontend/src/session/state.ts` — new `DiscoveryState` provenance fields (`provenance_available`, `complete`, `provider`, `fallback_provider`, `discovery_timestamp`, `queries`, `query_runs`, `tokens_spent`, `candidate_count`, `selection_statistics`, `objectives`, `unsearched_objective_ids`, `unresolved_objective_ids`, `failed_query_indices`, `failed_query_categories`, `unattempted_query_indices`, `limitations`) with nullable unknowns; live responses and restored summaries now map through `discoveryFromResponse` / `discoveryFromSummary`.
  - B4: `backend/tests/test_discovery_provenance.py` — new API-level journey test: a partial discovery (`FakeSearch(quota_after=1)`) flows POST /api/discover -> verify -> match -> report; asserts `generation_status == "partial"`, `discovery_metadata_available`, failed indices/categories, limitations, and per-entry `origin`/`query_themes`/`query_indices`.
  - B5: `docs/EXECUTION_PLAN.md` (DQ6 → `COMPLETED`, last-verified date refreshed), `docs/EXECUTION_LOG.md` (this entry).
- Verification:
  - Focused backend set: 95 passed, 0 failed.
  - Full backend suite: **749 passed, 0 failed** (exit 0). New tests: `test_discovery_provenance.py` 7 → 8.
  - Backend focused edits: `tests/test_limits_api.py`, `tests/test_selection.py`, `tests/test_session_lifecycle.py`, `tests/test_discovery_provenance.py` — 101 + 95 relevant runs all green before the full suite.
  - Frontend: `npx tsc --noEmit` clean; full `pnpm test` **217 passed** (214 + 3 new state tests); `pnpm build` OK.
  - Contract fixtures: `test_contract_fixtures.py` green in the full suite; no key was removed or renamed.
  - Protected S1 files: all 7 SHA-256 values unchanged from the Phase-1 baseline.
- Decisions:
  - The DQ6 change from a human-readable `QueryRun.error` to a safe `error_category` is kept; the two tests now assert the structured fields, preserving the no-secret-leak guarantee without restoring unsafe text.
  - Legacy sessions (no `provenance_version: 1` record) restore explicit `null`s / unknown values instead of fabricated `false`.
  - The frontend renders only what it already renders; the provenance fields are consumed for correctness of restored state, with no visual change.
- Limitations:
  - `retry_after_s` (slot-busy wait) is not persisted in the session summary (backend contract unchanged in DQ6); it is visible through per-query `retry_count` in restored `query_runs`.
  - No per-query start/end timestamps, only run-level timestamp plus `duration_ms`.
- Next: Batch 5 (DQ7 Advisor Discovery Context), or S4 end-to-end validation.

### 2026-11-24 — Batch 3 (DQ5 Type-Aware Selection, Objective Alignment & Honest Fit Scoring): COMPLETED
- Implemented:
  - DQ5.1: Type-aware selection in `backend/app/discovery/selection.py`:
    - Added opportunity type taxonomy (`OPPORTUNITY_TYPES`, `COMPATIBLE_TYPES`) and inference heuristics in `backend/app/matching/normalize.py`.
    - `infer_opportunity_type` classifies candidate/verified opportunities from claims, query themes, titles, and raw details into standard types: `internship`, `job`, `part_time_job`, `scholarship`, `fellowship`, `research_position`, `degree_program`, `grant`, `other`. Conservative fallback to `None` for ambiguous opportunities.
    - Type-aware fair allocation: when multiple active objectives exist (e.g. internship and scholarship), selection guarantees representation for each objective with matching candidates before filling remaining slots (up to 2 per host, max 5).
  - DQ5.2: Objective alignment dimension in matching (`backend/app/matching/matcher.py`, `scoring.py`, `normalize.py`):
    - Added `objective_alignment` dimension to `RequirementMatcher.match()`.
    - Evaluates opportunity against profile active objectives (`profile.search_signals.objectives`), assessing type compatibility, target field, academic level, compensation preference (`paid`/`unpaid`), and schedule.
    - Sets status: `SUPPORTED` (exact type & field), `PARTIAL` (adjacent type/field, or level difference), `CONTRADICTED` (type mismatch, unpaid when paid required), `UNKNOWN` (unverified type), or `NOT_APPLICABLE` (no objectives).
    - Preserves objective IDs (`obj.id`) in `evidence_ids` and `OpportunityMatch.objective_ids`.
    - Employment applicability: for pure employment/job opportunities, funding coverage (tuition/stipend) is marked `NOT_APPLICABLE`.
  - DQ5.3: Wrong-type exclusion (Q4 decision: EXCLUDE):
    - In `backend/app/discovery/selection.py`: candidates whose type strictly contradicts all active objectives are excluded from selection; `Selection.excluded_wrong_type` count recorded in session discovery data.
    - In `backend/app/matching/scoring.py`: `objective_alignment` added to `_ELIGIBILITY_DIMS`; contradicted alignment marks candidate `INELIGIBLE` and zeroes compatibility score.
    - In `backend/app/reporting/generator.py`: wrong-type candidates are excluded completely from report entries, preventing them from appearing in recommendations or the action plan.
  - DQ5.4: Minimum fit threshold:
    - Defined explicit fit thresholds: `MINIMUM_FIT_COMPATIBILITY = 40`, `MINIMUM_FIT_CONFIDENCE = 20`.
    - In `backend/app/reporting/generator.py`: opportunities below the minimum compatibility threshold are excluded from report entries only when `filter_below_threshold=True` (default: retained with a weak/moderate label); zero-fit opportunities (`compatibility_score == 0`) never receive rank 1. Application-preparation steps are generated only for strong targets (see the 2026-11-25 remediation entry).
    - Honest empty/limited recommendation state: when no opportunities meet the threshold, reports `n_opportunities = 0`, empty entries list, and explicit limitation notice.
  - DQ5.5: Honest priority labels and ranking:
    - Updated `_priority_label` in `backend/app/reporting/generator.py`: high priority requires strong compatibility (`compatibility_score >= 50`), confidence floor (`confidence_score >= 40`), at least one supported dimension, and eligible/potentially eligible status; moderate fit labeled medium priority; low fit (< 40) or zero fit labeled `"weak match — not a recommended target"`.
    - Updated `rank_key` in `backend/app/matching/ranking.py`: candidates with positive fit always rank above zero-fit / wrong-type candidates.
  - Frontend & API contracts:
    - `backend/app/schemas.py`: Added `objective_ids` to `OpportunityMatch` and `ReportEntry`.
    - `frontend/src/api/types.ts`: Added `objective_ids: string[]` to `ReportEntry`.
    - `frontend/src/api/contract.test.ts`: Added `objective_ids: true` to `REPORT_ENTRY` keys.
    - `frontend/src/test/fixtures/api/`: Regenerated with `BEYOND_WRITE_FIXTURES=1`.
  - Focused Unit Tests:
    - `backend/tests/test_selection_matching_dq5.py`: 12 tests covering all 12 specified scenarios (internship excludes scholarship, scholarship excludes jobs, correct type & field alignment, academic level penalty, multiple objectives individual alignment, no duplicate reporting for multi-compatible candidate, wrong-type exclusion from recommendations, zero-fit never rank 1, missing evidence no high-priority label, below-threshold exclusion, honest empty recommendation state, and legacy behavior unchanged).
- Verification:
  - Backend pytest: **741 passed**, 0 failed (baseline 729 + 12 new DQ5 tests, 18.78s).
  - Frontend vitest: **212 passed**, 0 failed (12 test files).
  - Frontend TypeScript: `npx tsc --noEmit` exited 0 (clean).
  - Frontend Build: `pnpm build` exited 0 (built client in 551ms).
  - Protected S1 files: All 7 files verified 100% SHA-256 byte-identical.
  - Frozen UI: 0 UI files or styles modified; the 4 intake fields are untouched.
  - Git: 0 Git commands executed.
- Next: Batch 4 (DQ6 Provenance or S4 validation).

### 2026-11-24 — Batch 2 (DQ3 Provider Error Handling & Bounded Retry + DQ4 Robust Candidate Extraction): COMPLETED
- Implemented:
  - DQ3: Provider error classification, fault-tolerant execution, bounded 429 retry, and per-query instrumentation.
    - `backend/app/discovery/base.py`:
      - Error hierarchy: `ProviderBadRequestError` (400), `ProviderAuthError` (401/403), `ProviderNotFoundError` (404), `ProviderRateLimitError` (429), `ProviderServerError` (5xx), `ProviderConnectionError`, `ProviderTimeoutError`, `ProviderResponseError`.
      - `QueryRun` dataclass instrumentation: `query_index`, `objective_id`, `outcome`, `http_status`, `error_category`, `duration_ms`, `tokens_spent`, `retry_count`, and `to_dict()`.
      - Fault-tolerant multi-query loop: transient provider failures (500, timeouts, connection issues, bad syntax) no longer abort the remaining queries; partial success reports `DiscoveryStatus.PARTIAL`.
    - `backend/app/discovery/groq_search.py`:
      - Accurate HTTP and network error classification.
      - Bounded 429 retry: retries at most once per query; only when provider's requested wait <= 10s; never waits > 10s; cumulative retry budget capped at 20s per run.
      - Concurrency slot held during HTTP calls and released while waiting for retry.
      - Never retries 400, 401, 403, 404, or permanent errors.
  - DQ4: Robust candidate extraction and deduplication.
    - Created `backend/app/discovery/extraction.py`:
      - JSON-first parser supporting arrays and objects with opportunity keys.
      - Markdown table extraction with strict header and separator row rejection.
      - Markdown link extraction: `[Opportunity Name](url)`.
      - Numbered and bulleted list parsing with introductory sentence rejection.
      - Anti-garbage filter: rejects generic titles, disclaimers, intro phrases, and empty titles.
      - URL validation: verifies http/https scheme, domain with dot, no spaces or control characters.
      - Deduplication by normalized URL and name/organization.
    - Integrated extractor into `GroqSearchProvider._extract_candidates`.
  - Frontend & API contracts:
    - `frontend/src/api/types.ts`: Updated `QueryRun` with optional instrumentation fields.
    - `frontend/src/test/fixtures/api/discover.json`: Regenerated with `BEYOND_WRITE_FIXTURES=1`.
  - Focused Unit Tests:
    - `backend/tests/test_provider_errors_instrumentation.py` (13 tests covering 400, 401/403, 404, 429, 5xx, connection/timeout errors, bounded 429 retry, retry eligibility, 20s budget, fault isolation, partial status, and no sensitive information leakage).
    - `backend/tests/test_candidate_extraction.py` (11 tests covering URL validation, title normalization, JSON array/object, markdown tables, header/separator rejection, markdown links, numbered lists with intro rejection, duplicate URLs, and mixed valid/invalid entries).
- Verification:
  - Backend pytest: **729 passed**, 0 failed (baseline 686 + 19 Batch 1 + 24 Batch 2, 23.22s).
  - Frontend vitest: **212 passed**, 0 failed (12 test files).
  - Frontend TypeScript: `npx tsc --noEmit` exited 0 (clean).
  - Frontend Build: `pnpm build` exited 0 (built client in 700ms).
  - Protected S1 files: All 7 files verified 100% SHA-256 byte-identical.
  - Frozen UI: 0 UI files or styles modified; the 4 intake fields are untouched.
  - Git: 0 Git commands executed.
- Next: Batch 3 (DQ5 Type-Aware Selection & Alignment).

### 2026-11-24 — Batch 1 (DQ1 Multi-Objective Intake + DQ2 Objective-Aware Query Generation): COMPLETED
- Implemented:
  - DQ1: Structured multi-objective intake from all four profile fields (`immediate_priority`, `career_goals`, `personal_story_background`, `target_fields_specializations`).
    - Added `Objective` and `ObjectiveType` schemas to `backend/app/schemas.py`.
    - Created `backend/app/analysis/objectives.py`: deterministic objective validation (`validate_objectives`), verbatim user quote verification, hallucination rejection, horizon categorization (`"now"` vs `"later"`), compensation (`"paid"` vs `"unpaid"`), schedule classification, duplicate consolidation with source union, and conservative regex fallback for English and French inputs.
    - Updated `backend/app/analysis/profile_analyzer.py` schema description and prompt rule 9.
    - Integrated validation into `submit_profile` in `backend/app/main.py`.
  - DQ2: Objective-aware query generation and fair slot allocation in `backend/app/discovery/queries.py`.
    - Replaced scholarship-only templates with objective-specific template families for `internship`, `job`, `part_time_job`, `scholarship`, `fellowship`, `research_position`, `degree_program`, `grant`, and `other`.
    - Fair round-robin slot allocation among active immediate objectives within the 4-query cap.
    - Future aspirations (`horizon == "later"`) are strictly excluded from search query slots and preserved in `unsearched_objectives`.
    - Any active objective unserved due to the 4-query budget is recorded in `unsearched_objectives`.
    - Eliminated the literal `"None"` bug in gap and general queries.
    - Backward compatibility preserved when no structured objectives exist.
  - Contract & Frontend:
    - Updated `frontend/src/api/types.ts` with `ObjectiveType`, `Objective`, and optional `objectives` / `unsearched_objectives`.
    - Updated `frontend/src/api/contract.test.ts` `SEARCH_INTENT` keys.
    - Regenerated contract fixtures in `frontend/src/test/fixtures/api/` with `BEYOND_WRITE_FIXTURES=1`.
  - Focused Unit Tests:
    - `backend/tests/test_objectives.py` (10 tests covering immediate internship, scholarship, multi-objective across fields, horizon classification, paid/unpaid constraints, English/French inputs, duplicate consolidation, hallucinated quote rejection, empty input, and keyword fallback).
    - `backend/tests/test_queries_objectives.py` (9 tests covering internship-only queries, job queries, scholarship queries, round-robin allocation, future aspiration slot exclusion, elimination of literal "None", 4-query cap, backward compatibility, and unserved objective tracking).
- Verification:
  - Backend pytest: **705 passed**, 0 failed (baseline 686 + 19 new tests, 21.09s).
  - Frontend vitest: **212 passed**, 0 failed (12 test files).
  - Frontend TypeScript: `npx tsc --noEmit` exited 0 (clean).
  - Frontend Build: `pnpm build` exited 0 (built client in 1.17s).
  - Protected S1 files: All 7 files verified 100% SHA-256 byte-identical.
  - Frozen UI: 0 UI files or styles modified; the 4 intake fields are untouched.
  - Git: 0 Git commands executed.
- Next: Batch 2 (DQ3 + DQ4).

### 2026-11-08 — Discovery plan: Q4 decided (documentation only)
- User decision Q4: **exclude wrong-type opportunities.** They never appear as recommendations (not selected for verification; not in report entries, the action plan or the advisor's opportunity list). They are kept internally for diagnostics only: `excluded_reason: "wrong_type"` and an `excluded_wrong_type` count, with the advisor given the count but no names. No UI change.
- Wrong type is defined in the plan: an established type that matches none of the searched objectives, through a tested compatibility table. Unknown types, `other` objectives and profiles without objectives exclude nothing. Correct-type low-fit opportunities stay under Q5.
- New open decision Q13: a run whose results are all wrong-type ends with zero report entries, which the R1 rule treats as unsuccessful; settle it during DQ5 after checking the existing screen state, with no new UI.
- Files changed: `docs/DISCOVERY_IMPROVEMENT_PLAN.md` (3.5, 3.6, 3.7, tests, risks, decisions, phase table, status line), `docs/EXECUTION_PLAN.md` (DQ intro, DQ5 row), `docs/EXECUTION_LOG.md`. No code, tests or configuration changed; no implementation phase started; no Git.
- Next: the user's approval of the plan and answers to Q1–Q3 and Q5–Q12.

### 2026-11-08 — Discovery audit and improvement plan (planning only, no code changed)
- Read-only audit of discovery (code, the running backend's request log, `/api/status`, offline runs of the pure query and parser functions):
  - no local opportunity cache exists;
  - the BigFuture scholarship came from Groq browser search in a `partial` run;
  - confirmed defects D1–D9: scholarship-only templates that ignore the priority when a field exists; literal `None` in gap queries; a fragile parser; every HTTP error treated as quota; per-query evidence not kept; no type check; no minimum fit; the advisor blind to discovery completeness; stale docs.
- Unproven (instrumentation needed): H1, a Groq 429 stopped the run; H2, run 1 had no candidate with a URL.
- Re-check before planning: D1–D9 all still present; two line references in the audit corrected (`queries.py:71`, `selection.py:75-113`).
- Plan written: `docs/DISCOVERY_IMPROVEMENT_PLAN.md`; tasks DQ1–DQ9 added to `EXECUTION_PLAN.md` as `NOT_STARTED`. Conflicts with the approved spec are surfaced as decisions, not applied: the §7.3 selection rule (Q1), the 4-query cap and search budget (Q2), and the §7.6 status set (kept unchanged).
- Files changed: `docs/DISCOVERY_IMPROVEMENT_PLAN.md` (new), `docs/EXECUTION_PLAN.md`, `docs/EXECUTION_LOG.md`. No code, tests, configuration or UI changed; no tests run (nothing to test); no Git.
- Next: wait for the user's approval and answers to Q1–Q12.

### 2026-11-08 — UAT remediation: R1–R4 and F5–F12
- R1 (rerun keeps the last successful results), COMPLETED:
  - backend: `sessions.py` (`last_good` snapshot of the complete result set), `main.py` (snapshot at the action-plan commit, chat kept in sync, `POST /api/session/{id}/restore-results`, `previous_results` in the summary); `tests/test_results_snapshot.py` (8);
  - frontend: confirmation before any rerun (`session/rerun.ts`), earlier results stay on screen during a rerun, and are restored on the server after a failed, rate-limited, incomplete or interrupted rerun. An incomplete report is not a success.
- R2 (interrupted analysis), COMPLETED: the session is created and stored before the long request; a run marker is stored; after a reload the frontend polls while `op_running` is set, then continues from the first unfinished stage or reports "interrupted". Defect found by the browser run and fixed: `SessionProvider` dropped the stored run marker (`SessionContext.tsx`); a provider-level test now covers it.
- R3, COMPLETED: `clickRoutes` removed; `data-nav` links with `role="link"`, keyboard Enter/Space; End session by `data-action`.
- R4, NEEDS_REVIEW (new banner): §6.4 session-lost notice above every non-landing screen; drafts kept.
- F5–F12, NEEDS_REVIEW (data bound into the approved markup; badges, Maya content and Download buttons hidden): Analysis (real stage states, stage 5 "not available"), Recover, Profile, Opportunities (failed-check rows with Retry, shortlist, sort, refresh with confirmation), Detail (`?id&g`, stale state), Plan, Advisor (typed send, Enter, suggested questions; a failed message is never shown as sent), Edit (change marking, priority comparison, confirmation). Shared parts in `src/screens/parts/` and `src/ui/report.tsx`.
- Copy corrected (§10): Recover's "Replace or remove the unsupported CV…" note was false without CV upload; it now says retrying uses the shown answers.
- Tests: backend 686 passed (all earlier IDs present); frontend 212 passed (new: `rerun.test.ts` 12, `results.test.tsx` 24), `tsc` OK, build OK; S1 hashes unchanged.
- Real-browser journey (headless Edge, real clicks and typing, SIMULATED providers labelled "[SIMULATED]"; phase 3 used the real provider path with a placeholder key): 43/43 checks, 0 console errors. Covered: input validation; the progress states; a temporary source failure with Retry; detail by ID; plan; advisor; Guide and Mission; refresh after success; Back/Forward; edit and regenerate with confirmation; a rate-limited third run showing the wait and keeping earlier results; a stale detail link; End session then Back; reload during the analysis (resumes, one session, no orphan); provider failure → Recover with the wait time and a real Retry; server restart → session-lost message, answers kept.
- Limitations: real Groq output not validated; the simulated journey is not the S4 sign-off; the build's existing chunk-size warning remains.
- Next: user visual review of F4–F12 and R4.

### 2026-11-08 — Real-browser UAT and remediation start
- UAT (headless Edge over DevTools, simulated providers labelled "[SIMULATED]"; no code changed): the backend pipeline completed end to end; Start and Review worked; everything after Review showed Maya's static sample. The progress screen was frozen and false; failures and rate limits were invisible; the advisor was unusable; many controls were misrouted by text navigation; a reload mid-analysis left an inaccessible session; a third run in an hour wiped results and then hit 429.
- User decisions: implement F5–F12 now. Rerun = warn and confirm, and keep the last successful results until a new run succeeds (R1). Survive interrupted analysis (R2). Remove text navigation (R3). Session-lost message (R4). F4 was used in the UAT; it stays NEEDS_REVIEW for its visual check.
- Plan updated with R1–R4.

### 2026-11-07 — F4 Screen 02 Review: NEEDS_REVIEW (functional criteria met)
- Changed: `src/screens/17249.tsx` only (same markup and classes). F3, F13 and F14 files untouched.
  - The four answers show read-only in the existing boxes: answer colour `#292925`, line breaks kept; "Not provided" in `#62625a` when empty.
  - Hidden or replaced sample content:
    - the "Illustrative session · Maya Rao" badge is hidden;
    - the "Meet Maya" note is reused as the empty state ("Nothing to review yet"), shown only when there are no answers;
    - the intro, panel and download copy now describe the user's own answers;
    - "weekly mission" is dropped from the direction line.
  - CV box (D2): "No CV" / "CV upload is coming later", the same description as Start, Replace/Remove hidden, `aria-disabled`.
  - "Begin analysis" is a real button: starts the pipeline and goes to `/analysis`. It is disabled (50% opacity) when the draft is invalid or a run is in progress, so no duplicate submission; §4.4 messages show under the buttons.
  - "Edit answers" is a real button that goes to `/start` (§10 replaces `/edit-inputs` here).
  - The approved disclosure sits under the buttons, with the notices for thin profiles.
  - Clicks on the answers never reach the click-text navigation.
- Tests: `src/screens/Review.test.tsx` (13). Frontend 176 passed; `tsc` OK; build OK; backend 678 passed; S1 files byte-identical.
- Note: after "Begin analysis", `/analysis` is still the static design until F5. With the local placeholder key, the profile request fails (503 `analysis_unavailable`) and that state is shown from F5/F6 on.
- Stopped for the user's visual review.

### 2026-11-07 — User visual review: F3, F13, F14 approved
- F3, F13 and F14 marked `COMPLETED`. They are not to be modified unless a genuine regression is found.
- The AI disclosure wording is approved for reuse on Screens 02, 11 and 12, subject to accuracy against Groq's applicable terms. The text makes no claim about Groq's retention ("according to its own policies"); S5-5 checks it against Groq's current published terms before release.
- The Guide keeps its Maya examples and the "Illustrative session" badge, identified as illustrative.
- Next: F4.

### 2026-11-07 — F14 Screen 08 Weekly Mission panel: NEEDS_REVIEW (functional criteria met)
- Changed: `src/screens/18376.tsx` (same markup; content hidden or corrected).
  - The existing yellow "Guidance note" is the one honest panel: "Weekly Mission is planned for a later version." / "Nothing on this page is generated yet." (spec §10 row 08, word for word).
  - Hidden with `hidden`: the contents column, all 8 sample sections, the intro sentence, "Refresh this week's report", and the "Illustrative session · Maya Rao" badge (no sample content remains for it to describe).
  - The "Next step" box keeps "Ask the advisor" (to `/advisor`). Its copy now refers to the action plan, and a white "Open action plan" button (the existing secondary button style) goes to `/action-plan`.
- Tests: `src/screens/Mission.test.tsx` (4). A visible-text check caught the leftover badge; fixed in the same task (the test was right, the screen was wrong).
- Full checks: frontend 163 passed; `tsc` OK; build OK; backend 678 passed; S1 files byte-identical.
- Stopped here on the user's instruction. F3, F13 and F14 await visual review; F4 onward wait for F3.

### 2026-11-07 — F13 Guide + End session: NEEDS_REVIEW (functional criteria met)
- Changed:
  - `src/App.tsx`: the `/end session/` text pattern is removed. End session runs only from the "End session" button itself: DELETE (a 404 counts as done), then clear state and sessionStorage, then go to `/`. A guard stops double clicks.
  - `src/screens/18730.tsx` (same markup; copy corrected or hidden per §10 row 10):
    - "Explore up to 5 checked opportunities" replaces "10–15" and "contains 12"; the plan copy now matches the plan's real horizons.
    - The Weekly Mission section and its contents entry carry `hidden`; "Ask your Strategic Advisor" is renumbered 04.
    - "Download reports" is hidden; the download paragraph is replaced by "Copy anything you want to keep…".
    - The next-step button reads "Ask the advisor" (goes to `/advisor`).
  - `src/screens/17175.tsx`: its "download reports" sentence is corrected the same way (part of F3's pending review).
- Failure found and repaired (one attempt):
  - Symptom: clicking the "Current session only" header label sent `/start` to `/analysis`.
  - Root cause: the legacy text matcher climbed from the label to the page root, whose text contains "Begin my analysis".
  - Fix: the walk stops at the header's `Session navigation` group. All other matching is unchanged.
  - Regression tests: this click on 12 routes (no navigation, no DELETE), plus a check that ordinary click navigation still works.
- Tests: `src/screens/Guide.test.tsx` (27 tests, including the regressions). Frontend 159 passed; `tsc` OK; build OK; backend 678 passed (all 416 original IDs and every later ID present); S1 files byte-identical.
- Limitation: the header "End session" control is still the Figma `div` (mouse only). It becomes a real, keyboard-focusable button as each screen's own task converts its header.
- Next: F14.

### 2026-11-07 — F3 Screen 01 Start: NEEDS_REVIEW (functional criteria met)
- Changed: `src/screens/17175.tsx` (same markup and classes), new `src/copy.ts`.
  - The four "Text input" boxes hold a `<textarea>` with the example lines as placeholders. Typed text uses the design's answer colour `#292925`. The box gains `focus-within:border-[#292925]` as its keyboard focus state.
  - §4.4 messages appear under a field after the first "Begin" attempt (13 px medium, `#292925`, `role="alert"`). Notices are shown under the button.
  - "Begin my analysis" is a real `<button>` (same classes plus a focus outline): validates, then goes to `/review`. It no longer jumps to `/analysis` through the click-text matcher.
  - Clicks inside the form stop before the matcher.
  - CV upload deferred (D2): the upload box stays, is marked `aria-disabled`, and its copy now says upload isn't available. There is no file input.
  - AI disclosure (O1) under the button.
- Tests: `src/screens/Start.test.tsx` (10). Frontend 126 passed; `tsc` OK; build OK.
- Needs the user:
  1. A visual check of `/start`: textarea look, error style, focus border, upload-box copy.
  2. Confirm the disclosure wording. The approved O1 text mentions CV text; with CV deferred I removed only the CV clauses: "Your answers will be sent to our AI provider, Groq, to generate your analysis. Groq processes submitted data according to its own privacy and data-retention policies."
- Next: F13 and F14 (they depend only on F2). F4 onward wait for this review, because F3 sets the pattern for every later screen.

### 2026-11-07 — F2 Session state, pipeline, router: COMPLETED
- New:
  - `src/forms/profile.ts`: `ProfileDraft` (§4.1 keys), `validateDraft` (every §4.4 row; the "no CV" notices always apply, D2), `toProfileInput`, `normalizeText` (same rules as the backend), `changedFields`.
  - `src/session/state.ts`: the §9.2 state, reducer, `DiscoveryState`, sessionStorage `beyond.v1` (session ID, generation, drafts only).
  - `src/session/pipeline.ts`: `run`, `resume`, `retryCandidate`, `restore` (GETs only, shared by concurrent calls), `sendChat`, `endSession`.
  - `src/session/SessionContext.tsx`: a synchronous store with `useSyncExternalStore` (the pipeline reads state right after dispatching); `SessionProvider`, `useSession`.
  - `src/navigation.ts`: `go` and `currentLocation`, with the query string.
- Changed:
  - `src/App.tsx`: location state includes the query; routes match the path; imports `go`.
  - `src/main.tsx`: wraps `App` in `SessionProvider`.
- Tests: `profile.test.ts`, `state.test.ts`, `pipeline.test.ts`, `App.test.tsx` (each of the 13 routes renders exactly the same HTML as the bare screen). Frontend 116 passed; `tsc` OK; build OK; no React warnings.
- Decisions:
  - Automatic retry: once, only for retryable errors, after `Retry-After` (or 5 s), and only for verify, match, report and plan. Profile and discover are never auto-retried: they can create a session or spend search quota.
  - In the verify loop, `retry_limit_reached`, `busy`, `rate_limited`, `timeout` and `network` mark the row and the loop continues.
  - **Deviation from §9.3 (temporary):** `clickRoutes` keeps all its patterns until every screen has real controls. Removing them now would break navigation on the still-static screens. Each screen task replaces its controls with real buttons that stop the click from reaching the matcher, and the last screen task trims `clickRoutes` to the six tabs plus the wordmark.
  - After a reload, candidate names for failure rows aren't available: there's no GET for the full discovery response; rows fall back to the candidate ID.
- Next: F3.

### 2026-11-07 — F1 Test tooling, API layer, proxy: COMPLETED
- Dev dependencies (approved in spec §9.1/§12.2; exact versions, each at least 3 weeks old): `vitest@5.0.5` (supports Vite 8), `jsdom@30.1.3`, `@testing-library/react@16.3.3`, `@testing-library/user-event@14.6.8`, `@testing-library/dom@10.4.2` (peer of the React library). Existing resolved versions unchanged (Vite 8.0.5, React 19.2.4, TypeScript 5.9.3); pnpm reordered `devDependencies` alphabetically.
- Changed:
  - `frontend/package.json` (`test`, `test:watch` scripts), `pnpm-lock.yaml`.
  - `vite.config.ts`: `server.proxy` `/api` → `http://127.0.0.1:8000`, overridable with `BEYOND_API_TARGET` (D4).
  - `tsconfig.json`: includes `vitest.config.ts`.
  - `src/vite-env.d.ts`: types `VITE_API_BASE_URL`.
- New:
  - `vitest.config.ts`, `src/test/setup.ts`.
  - `src/api/types.ts`, `client.ts` (`ApiError`, `request()`, timeouts, `parseRetryAfter`), `endpoints.ts` (§9.1 timeouts).
  - Tests: `src/api/client.test.ts`, `contract.test.ts`.
  - `backend/tests/test_contract_fixtures.py`: writes and checks the 15 JSON fixtures in `frontend/src/test/fixtures/api/` (normalized, deterministic).
- Tests:
  - frontend `tsc` OK, 35 passed, `build` OK;
  - backend 678 passed, no ID missing;
  - manual: backend on :8000 and Vite on :8443, then `/api/status`, `POST /api/session` (201) and a 404 envelope all came through the proxy; both servers stopped afterwards.
- Decisions:
  - `request()` never retries (retry policy belongs to the pipeline, §9.4).
  - A non-envelope error (for example, a proxy HTML page) becomes `http_error`, retryable for 5xx and 429.
  - The contract test pairs `Record<keyof T, true>` key lists (checked by `tsc`) with the backend fixtures (checked at runtime).
- Next: F2.

### 2026-11-07 — B8 Retrieval endpoints: COMPLETED (S3 backend part done)
- Changed:
  - `backend/app/main.py`: `GET /api/session/{id}/report`, `/action-plan` (404 `not_found` when absent) and `/advisor/history` (`{messages: [{role, content}]}`, last 10). GETs take no lease, count as activity and change nothing.
  - New `backend/tests/test_retrieval.py` (6 tests). Covers:
    - a full journey with fakes, then a reload rebuilt from GETs only, equal to the POST responses;
    - not-found cases;
    - history bounding;
    - GETs during a running operation;
    - GETs change nothing;
    - regeneration hides the old results.
- Tests: full suite 676 passed; all 416 original IDs and every ID added since are present; 3 repeats of the new and lifecycle files stable; `pip check` clean; S1 files unchanged.
- Next: F1.

### 2026-11-07 — B7 Common error format: COMPLETED
- Changed:
  - `backend/app/errors.py`: handlers for `HTTPException` (404 `not_found`, 405 `method_not_allowed`, others `http_error`) and `RequestValidationError` (422 `validation_error`, `detail.fields = {field: message}`, without the `body.` prefix); helpers `session_not_found`, `not_found`, `prerequisite_missing` (`detail.missing_step`), `unknown_ids` (`detail.ids`), `message_invalid`.
  - `backend/app/main.py`: all 28 `HTTPException`s converted; every message text kept.
    - Profile 503 → `analysis_unavailable`; advisor 503 → `advisor_unavailable`. Both are retryable with `Retry-After: 30`; the safe diagnostics move to `detail.reason` and `detail.llm_chain`.
    - `POST /api/session` → 201 (deferred from B2).
- Test changes (only where a test read the old shape, or the 201): 19 substring checks moved from `["detail"]` to `["error"]["message"]` across 7 files; the 503 checks read `error.code`; 4 status checks expect 201 for `POST /api/session`; `test_older_http_exceptions_keep_detail_shape` now asserts the envelope (its name is kept so the test ID stays stable; the docstring explains).
- New `backend/tests/test_error_envelope.py` (35 tests): one per code the backend produces; each checks the exact keys, `retryable` from the §8.1 table, and `Retry-After` on 429/503.
- Tests: full suite 670 passed; no earlier test ID missing; S1 files unchanged.
- Decisions:
  - The legacy `/api/match` "missing shape" error stays **400** with code `validation_error` (B7 keeps status codes; §8.1 lists `validation_error` under 422).
  - An empty `opportunity_ids` list is 400 `unknown_ids`.
  - The CV codes (`cv_*`, `length_required`, `cv_processing_timeout`) aren't produced: CV upload is deferred (D2).
- Next: B8.

### 2026-11-07 — B6 Verification merge and retry: COMPLETED
- Changed:
  - `backend/app/verification/extract.py`: `ExtractionOutcome`; `extract_detailed()` marks provider quota and a busy llm slot as transient. A quota error caused only by repair exclusion stays a permanent bad-output failure. `extract()` behaves exactly as before (busy still propagates). Subclasses overriding only `extract()` are honoured.
  - `backend/app/verification/pipeline.py`: `VerificationOutcome`, `verify_detailed()`, `verify_many_detailed()` (same per-candidate verify slot). A fetch is transient when S1's `error_kind == "transient"`. `verify` and `verify_many` are unchanged.
  - `backend/app/main.py` (verify):
    - IDs must be in `selected_ids` (400 `not_selected`); at most 5 (422); `limit` ignored; no IDs means every selected candidate.
    - Already-verified IDs come back cached (no fetch, no LLM, no verify limit used).
    - A temporary failure is recorded in `verification_failures` and answers 503 `verification_temporarily_unavailable` (`Retry-After: 5`).
    - 3 attempts per candidate and 15 work requests per generation, then 409 `retry_limit_reached`.
    - Results merge by ID in selection order.
    - A one-ID request answers `{verified, cached}`.
  - `backend/app/sessions.py`: `verify_requests` is cleared with each new generation.
- Test changes required by the B6 contract (intent kept, each justified):
  - `test_verification_pipeline_api.py`: `_seed_session` also seeds `selected_ids` (a real discovery run stores them). `test_api_verify_selected_ids_only` reads the one-ID object shape (§8.2).
  - `test_limits_api.py`, the S2 atomicity tests:
    - The request under test now names `c1`, `c2`. The "earlier committed results" case verifies a different candidate (`c3`), because re-requesting verified IDs is now a cached success.
    - `test_verify_llm_busy_during_second_extraction` and `test_verify_quota_keeps_no_claims_warning` expect a temporary failure (503, recorded, nothing in `verified`) instead of 429 / no-claims-warning. §11.2.7 moved exactly these two behaviors to B6.
    - The verify-slot contention cases still expect 429 `busy` with nothing stored.
  - New `backend/tests/test_verify_merge.py` (20 tests).
- Tests: full suite 635 passed; no earlier test ID missing; 5 repeats of the slot, lifecycle, S2 API and merge files, 124 passed each; S1 files unchanged.
- Decisions:
  - A multi-ID request stays all-or-nothing for `verified`; its temporary failures are still recorded.
  - Cached answers don't count toward the 15-request cap or the verify rate limit.
  - Unknown IDs keep the old 400 message until B7.
  - The 503 carries `Retry-After: 5` (the frontend's single automatic retry, §7.4).
- Next: B7.

### 2026-11-07 — B5 Candidate selection: COMPLETED
- Changed:
  - New `backend/app/discovery/selection.py`: `select_for_verification`, `relevance_hits`, `source_quality`; k ≤ 5, at most 2 per host, no-URL candidates excluded and counted.
  - `backend/app/sessions.py`: `Lease.start_generation()`.
  - `backend/app/main.py` (discover): an admitted run starts a new generation (clears later results; IDs restart at c1); stores and returns `selected_ids` and `unchecked_without_url`; every outcome, including `no_candidates`, returns the same field set.
  - `backend/tests/test_verification_pipeline_api.py`: `test_discover_assigns_stable_candidate_ids` now expects a second run to restart at c1 with generation + 1. Spec §7.1 and §7.7 replace "numbering continues across runs".
  - `backend/tests/test_session_lifecycle.py`: one assertion now expects the generation bump on discover.
  - New `backend/tests/test_selection.py` (21 tests).
- Tests: full suite 615 passed; no earlier test ID missing; S1 files unchanged.
- Decisions:
  - The generation moves forward after the request passes admission (a 404, 400, 409 or 429 changes nothing), before searching.
  - The three funding words count as one term in `relevance_hits`.
  - A theme absent from the query order sorts last.
- Next: B6.

### 2026-11-07 — B2 Session lifecycle: COMPLETED
- Changed:
  - `backend/app/sessions.py`: rolling expiry (`touch`, `get(touch=True)`); `active_ops`, `op_running`, `generation` and a per-session lock; `lease()` with 409 `operation_in_progress`; `Lease.commit` with 409 `session_ended` / `stale_generation`; clearing later results on a new generation.
  - `backend/app/main.py`: every expensive endpoint runs inside a lease, with S2's per-session admission inside it. Writes go only through `commit`.
    - Profile: commits a new generation; an unknown `session_id` is 404 `session_not_found`; the response adds `generation` and `cv_used: false`.
    - Later endpoints accept an optional `generation`.
    - Advisor history is written only on commit, one message at a time.
    - New `GET /api/session/{id}` summary.
  - `backend/tests/test_limits_api.py`: `test_eleventh_session_across_both_paths_is_rate_limited` now expects 404 for the unknown session and uses `session_id: null` for the 11th creation. Spec §6.2 replaces the silent re-creation. Intent unchanged.
  - New `backend/tests/test_session_lifecycle.py` (34 tests).
- Tests: full suite 594 passed; no earlier test ID missing; lifecycle, S2 API and slot files 5 repeats, 104 passed each; S1 files unchanged.
- Decisions:
  - `POST /api/session` stays 200 (adds `generation: 0`); the 201 from §8.2 moves to B7.
  - 409 `operation_in_progress` is `retryable: true`; `stale_generation` and `session_ended` are not (the client must reload first, §8.1).
  - `GET /api/session/{id}` and `GET …/analysis` count as activity; `/api/status` and `/health` don't.
- Limitation: a commit-time generation change can only come from another leased operation, which the one-operation rule prevents. The check is defensive and unit-tested directly.
- Next: B5.

### 2026-11-07 — B1 Profile contract: COMPLETED
- Checked against spec rev 118 §4.1–4.3 and §12.1 B1 before starting. Two clarifications of the plan's definition of done: other validation 422s keep FastAPI's `{"detail": [...]}` until B7; only the new `empty_profile` uses the `{"error"}` envelope.
- Changed:
  - `backend/app/schemas.py`: `normalize_text`, `is_valid_priority`, cap constants; `ProfileInput.immediate_priority`, normalization and caps validators, `is_empty()`; `ProfileAnalysis.immediate_priority`; `SearchIntent.from_analysis` uses the priority first.
  - `backend/app/analysis/profile_analyzer.py`: prompt rule 8.
  - `backend/app/main.py` (`submit_profile`): 422 `empty_profile` before any session or limit; priority copied from the request; D7 cleanup.
  - `backend/tests/test_api.py`: `test_profile_endpoint_rejects_empty_profile` now expects 422 `empty_profile` instead of 503. The spec mandates this (§4.3); it is the only assertion changed.
  - New `backend/tests/test_profile_contract.py` (34 tests); 2 tests added to `test_profile_analyzer.py`.
- Tests: full suite 560 passed (524 + 36); no earlier test ID missing; S1 files unchanged.
- Decisions:
  - Caps: story 6,000; other strings 2,000; lists 20 items; `career_goals` items 2,000 (the UI sends one item up to 2,000, so the generic 500 would reject valid input); other list items 500. `target_fields_specializations` keeps the generic 500 on the server; the 120 limit from §4.1 is enforced in the frontend (§4.4).
  - D7 applied: a session created by the request is deleted on any analysis failure.
  - The empty-profile message reuses the §4.4 wording.
- Limitation: unknown request fields are still silently ignored (unchanged Pydantic default); the frontend must send exact field names (F1 types).
- Next: B2.

### 2026-11-07 — Execution system established
- Created `CLAUDE.md` (root), `docs/EXECUTION_PLAN.md`, `docs/EXECUTION_LOG.md`. No code changed.
- Checked the state: backend suite 524 passed; `pip check` clean; the 7 S1 files match their recorded SHA-256 values; `npx tsc --noEmit` OK.
- The plan follows spec rev 118 §12 (B1–B8, then F1–F14) and the S3 audit findings.
- Next: B1.

### 2026-11-07 — S2 discovery-status correction (completed before this log existed)
- Changed: `backend/app/discovery/base.py` (`SharedSearchBudgetExhaustedError`, `shared_budget_stopped`), `discovery/groq_search.py` (the budget guard raises it), `main.py` (the flag and status override rely only on it), `tests/test_limits_api.py` (1 test replaced by 5).
- Tests: 114 relevant passed; full suite 524 passed.
- Decision: a Groq 429 with no curated fallback keeps the existing `budget_exhausted` status, as before S2, with `shared_budget_exhausted` false.
