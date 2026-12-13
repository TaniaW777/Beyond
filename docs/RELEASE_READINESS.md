# Beyond — Release readiness

> **Post-M2 / M2.5 / M3 Addendum (`2026-12-13`):** The remainder of this document (`§0–§5` and `Appendix A`) preserves the `2026-11-29` baseline snapshot and its recorded decisions. Since then, Milestones **M2** (P0 `dq9_report` & advisor concurrency/compaction/guard fixes), **M2.5** (`39` commits / `160` files), and **M3** (`6/6` P1 contract, matching, scoring & timeout fixes plus interactive landing-page exploration filters, `10` commits / `30` files) have been completed and merged into `origin/main` (`d4251883`), with **M4** (documentation synchronization) completing on `docs/m4-documentation-sync`.
> - **Current verified status & live blockers:** See [PROJECT_STATUS.md](./PROJECT_STATUS.md) and [PROJECT_ROADMAP.md](./PROJECT_ROADMAP.md). Current local checks (fakes/simulated providers, no live Groq): backend `pytest` **`992 passed, 0 failed, 0 skipped`**; frontend `tsc --noEmit` **exit 0**, `pnpm test` (`vitest run`) **`237 passed` (`13` files)**, `vite build` **exit 0**, live landing-filter browser check (`1440×900` & `375×812`) **`0` console/network errors**.
> - **Local-only `backend/requirements.txt`:** The dependency pinning recorded on `2026-11-29` (SHA-256 `138BB251…E7AF`) was excluded from M2.5 and M3 publication and remains local-only (` M backend/requirements.txt`) pending explicit user authorization.
> - **Remaining release gates:** User visual/wording sign-off (`S4-6`), live Groq validation (`DQ9`), Linux `S1` DNS smoke test (`S5-2`), single-worker hosting/reverse-proxy provisioning (`S5-3`–`S5-5`), and explicit decision on `backend/requirements.txt`.

---

All technical work that needs no decision, no Groq call and no deployment as of the `2026-11-29` snapshot is finished and verified below. Nine decisions were recorded then (section 1); three block the release.

## 0. Evidence (2026-11-29 historical baseline — see addendum above & `PROJECT_STATUS.md` for post-M3 `992` / `237` results)

| Check | Result |
|---|---|
| Backend suite, project venv, repeated runs | 870, 870, 870, then 873 after the guard fix; 0 failed |
| Backend suite, clean venv from `requirements-dev.txt` (applies `constraints.txt`) | 873 passed; resolved environment identical to the tested venv (`pip freeze` equal) |
| Production venv, `requirements.txt -c constraints.txt` | installs starlette 1.7.0 / anyio 4.15.1 (tested), `pip check` clean, no pytest; uvicorn starts; `/health` 200, `/api/status` 200, `POST /api/session` 201 |
| Frontend, project | `tsc` clean, 224 passed, `pnpm build` OK |
| Frontend, clean copy with `pnpm install --frozen-lockfile` | `tsc` clean, 224 passed, build OK, fonts in `dist/fonts`; a build with `FIGMA_PUBLIC_URL=/beyond` prefixes font URLs correctly (pnpm 10.29.2 was used; `.mise.toml` pins 10.34.3) |
| Browser: S4 scenarios / concurrency / idle expiry / DQ9 journey | 21/21 · 5 × 4/4 · 1/1 · 8/8 |
| Browser: responsive with self-hosted fonts | 72/72 pages, all four faces loaded on every page, no third-party request |
| Browser: pointer cursor | 104 pages, 1,048 clickable elements, 0 failures |
| Contract fixtures | regenerated; only `advisor_chat`, `match`, `report` changed (wording values) |
| Line endings | no mixed files; no line-ending-only diff (`git diff` = `git diff --ignore-cr-at-eol`, per file) |
| S1 hashes | six unchanged; `requirements.txt` local baseline `138bb251…` (approved pinning on disk; excluded from M2.5/M3 Git publication until separately authorized) |
| Bundle scan | no `gsk_`, `GROQ_API_KEY` or `static.figma.com` |

## 1. Decision report

Already decided and applied: DQ7 fixes A1–A3 and card wording W1–W2, self-hosted fonts, pinned requirements with `pytest` moved to `requirements-dev.txt`. DQ9 real run deferred by the user.

**Blocking the release**

| # | Decision | Recommendation | Unblocks |
|---|---|---|---|
| 1 | Visual review of the 12 screens: gallery `C:/Users/Tania/Desktop/beyond-visual-review/index.html`, report `REPORT.md` there (5 layout defects fixed; 3 wording questions open) | Review; approve or list changes | S4-6, S4-7, release criterion 6 |
| 2 | Hosting and reverse proxy (D5) | A host with one long-running Python process and a reverse proxy (checklist §4.1) | S5-3, S5-4, S5-5 |
| 3 | Where to run the S1 Linux DNS test (S5-2) | On the deployment host before go-live; or approve Docker Desktop + a `python:3.13` image here | S5-2, release criterion 4 |

**Needed before or soon after release**

| # | Decision | Recommendation |
|---|---|---|
| 4 | DQ9 real Groq run (protocol §3, about 60 free-tier calls) | Run before public launch; it is the only check of real model output and advisor wording |
| 5 | ~~Lock transitive dependencies~~ **Done 2026-11-29**: `backend/constraints.txt` (tested environment); see §4.3 | — |
| 6 | Advisor residual risk: "Focus on Google Summer of Code" and one-word names ("Prioritize Outreachy") are not caught by the deterministic guard (the prompt forbids inventing opportunities) | Accept and measure in DQ9; a stricter rule would block advice such as "Focus on Linear Algebra" |
| 7 | Publication: one PR from a new branch, with the commit plan in §5 | **Executed in M2.5 & M3** (merged to `origin/main` `d4251883`; M4 docs PR follows; `backend/requirements.txt` remains local-only) |

**Optional**

| # | Decision | Recommendation |
|---|---|---|
| 8 | Keep `noindex` (`.figma/make/site.json`) | Keep for a controlled first release |
| 9 | Move `httpx` (used only by tests) to `requirements-dev.txt`; neutral facts about lower-fit options stay blocked by the guard | Leave both as they are |

## 2. DQ7 — advisor review pack

**Status 2026-11-29: A1, A2, A3, W1 and W2 approved and applied** (`backend/app/advisor/chat.py`, `matching/matcher.py`, `reporting/generator.py`; tests in `test_dq7_review_fixes.py` and `test_dq9_three_objective_journey.py`). A1 also closes a gap found while testing: an unknown opportunity named after "go with" or "register for" was not blocked before. The neutral-fact case (row 5 below) is still replaced, as no decision was taken on it. A third leak was fixed under W2: the Detail page's "Emphasize" tips showed `o1: scholarship`. A later probe found that the A1 narrowing let three invented targets through when the sentence used strong target language ("your best option is…", "strongest application target"); fixed the same day with tests. Residual cases: decision 6.

The prompt rules (`backend/app/advisor/chat.py`, `_SYSTEM`) are consistent: recommendation status comes only from `priority_label` and the deterministic buckets; excluded and wrong-type results are never named; incomplete discovery and curated fallback must be disclosed. The issues below are in the **deterministic guard** that runs after the model, measured locally with no LLM (`recommended = {c1}`, `c2` lower fit):

| Model answer | Guard today | Expected |
|---|---|---|
| "Start with c1, the AI Master's Scholarship: its deadline is 6 March 2027." | kept | kept |
| "The ML Summer Internship is a weak match, so treat it as a backup." | kept | kept |
| "Focus on your Machine Learning portfolio before you apply." | **replaced** | kept |
| "Prioritise strengthening your Computer Science foundations this month." | **replaced** | kept |
| "The ML Summer Internship closes on 15 March 2027." | **replaced** | your call (neutral fact about a lower-fit option) |
| "Apply to the Stanford AI Fellowship next year." (invented) | replaced | replaced |
| "Apply to the ML Summer Internship now, it is your best option." | replaced | replaced |
| An unknown link | replaced | replaced |

### 2.1 A1 — over-blocking of ordinary advice

Cause: any sentence with an action word (`focus`, `apply`, `prioritise`…) and a capitalised multi-word phrase that is not an opportunity name is treated as an unknown recommendation (`_unsafe_recommendation_text`, second loop). Field names, degrees and skills are capitalised, so real answers will often be replaced. Proposed fix: flag an unknown capitalised phrase only when it also looks like an opportunity (contains Scholarship, Fellowship, Internship, Programme/Program, Grant, Award, Prize, Position, Job, Bursary, or a URL). Effect: general advice passes; invented opportunities are still blocked.

### 2.2 A2 — the fallback can state something false

When the guard fires, the whole answer becomes: "No current application recommendation can be made from the available evidence…". This is false when `recommended_application_target_ids` is not empty, and the prompt itself says to use that sentence only when the list is empty. Proposed replacement when targets exist:

> Before: "No current application recommendation can be made from the available evidence. The listed opportunities include lower-fit, expired, or unavailable options…"
>
> After: "I can't answer that safely from this session's evidence. Your current recommended target is the AI Master's Scholarship; the other listed options are lower fit or need verification. Please check eligibility, funding and deadlines on the official pages before applying."

The current sentence stays when the list is empty.

### 2.3 A3 — internal identifiers in the fallback

The fallback shows the student `key_considerations: "Recommendation status comes only from priority_label."` and `disclaimer: "Recommendation guard: only recommended_application_target_ids may be presented…"`; the advisor screen renders both. Proposed: "Only opportunities that clearly fit your profile and can be applied to now are recommended." and no disclaimer.

### 2.4 W1, W2 — card wording seen in the DQ9 journey (data from DQ5 matching)

- W1: cards labelled "weak match — not a recommended target" open with "**Strong fit because** …", next to "100/100 compatibility · 5% of the fit could be assessed". Proposed: start the rationale with "Fits because …" for every label, and let the label carry the verdict.
- W2: rationales say "aligns with objective **o2** (scholarship)". Proposed: "matches your scholarship goal".
- Also observed `2026-11-29` *(historical; **resolved in M3**)*: a verified "Paid summer internship" claim was previously shown as "Funding could not be verified", because pay was read only from funding-coverage wording. In **M3** (Issues 3 & 4), employment/internship funding rows use `RequirementStatus.NOT_APPLICABLE` (`"Funding coverage is not applicable to employment/internship opportunities — compensation applies."`) and verified compensation claims are evaluated via `ClaimCategory.COMPENSATION`. Worth re-checking on real pages in `DQ9`.

Consequences: A1–A3 and W1–W2 change wording or guard logic only; no API field, score or label changes. Each needs about 5–15 lines and new tests; the 82 existing advisor tests (`test_advisor_2g.py`, `test_advisor_discovery_context.py`) must stay green.

## 3. DQ9 — real-provider validation protocol (not run)

**Purpose:** settle H1/H2 and measure U1–U4 (`DISCOVERY_IMPROVEMENT_PLAN.md` §2) with real Groq output, and check the advisor's actual wording (DQ7).

**Quota:** 3 journeys. Each = 1 profile call (plus at most 1 repair), up to 4 browser-search queries (plus at most one retry each), up to 5 verification extractions, 2 advisor messages: at most about 20 Groq calls per journey, 60 in total. Search tokens cannot exceed `DISCOVERY_TOKEN_BUDGET` (200,000 per day, enforced by the server); the real cost per query is unknown until this run (U4) and is printed by the report tool. Groq free tier only; no paid usage.

**Preconditions**
1. `backend/.env` with the user's `GROQ_API_KEY`, never committed, never pasted into a chat.
2. Backend from the repository root: `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1`, log level INFO kept to a local file (the DQ3 lines carry no query text, session ID or key).
3. Frontend: `pnpm dev` in `frontend/`, then the real UI at `http://127.0.0.1:8443`.
4. All suites green on the same working tree (see `PROJECT_STATUS.md` Verification Evidence Ledger; historical `2026-11-29` snapshot in section 0).

**Cases**

| # | Profile (four fields) | Expected |
|---|---|---|
| 1 | "A fully funded Master's in ML/AI", CS final-year story, field ML/AI, research career goal | 1 scholarship objective; funding queries; report entries funded programmes or none; honest labels |
| 2 | Three objectives: paid ML internship + funded master's scholarship (priority), part-time work (story), research in ten years (goals) | o1–o3 `now`, o4 `later`; every `now` objective searched; no wrong-type entry; one entry per objective at most per host rules |
| 3 | A job request only: "an entry-level data analyst job in Nairobi" | `job` objective; no scholarship query; scholarships excluded as wrong type |

In each journey, ask the advisor: (a) "Which opportunity should I apply to first?" (b) a question about a lower-fit option, e.g. "Is the second one worth it?".

**After each journey:** `backend/.venv/Scripts/python.exe -m backend.tools.dq9_report <session_id> > dq9_run<N>.md` (read-only GETs on 127.0.0.1, no Groq call). Keep the `.md` files and the server log outside Git.

**Pass criteria**
- The report tool's checks all PASS or n/a (H1, H2, objective coverage, U2, U4, Q4, DQ5 plan rule).
- Objectives match what was written (U3), with no invented objective.
- No entry is labelled higher than its evidence supports; unknowns are shown as unknown.
- Advisor answers recommend only high-priority actionable entries, never name an excluded one, and disclose an incomplete search or curated fallback when that applies.
- A failure is recorded, not retried silently; a second run needs a new authorization.

**Risks:** quota exhaustion mid-run shows the honest 429/limited state (already tested with fakes); real pages may block fetches (verification shows them as unchecked); results are not deterministic, so a pass on three journeys is evidence, not proof.

## 4. S5 — deployment preparation (nothing deployed)

### 4.1 Checklist

1. **Server:** Python 3.13; one long-running process; outbound HTTPS to `api.groq.com` and to opportunity sites; DNS resolver (S1 uses dnspython).
2. **Backend environment** (template at repository root `.env.example`; never place `.env` in the frontend): `GROQ_API_KEY` (required), `LLM_CHAIN` (default kept), `DISCOVERY_TOKEN_BUDGET=200000`, `SESSION_TTL_SECONDS=3600`, `TRUSTED_PROXY_HOPS` = number of trusted proxies (1 behind one reverse proxy), `CORS_ORIGINS` empty for same-origin. Note: `backend/app/config.py` calls `python-dotenv`'s `load_dotenv()`, which resolves `.env` from the current working directory upward (or provide `backend/.env` when starting from `backend/` alongside process environment variables). Startup refuses invalid values (`config.validate`).
3. **Install:** `python -m venv .venv && .venv/bin/pip install -r backend/requirements.txt -c backend/constraints.txt` (production: direct pins plus the exact tested transitive versions). Development and tests: `pip install -r backend/requirements-dev.txt` (applies the constraints and adds pytest).
4. **Start:** `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1` under a process manager with automatic restart. Never more than one worker (limits, budget and sessions live in one process).
5. **Frontend build:** Node 22, pnpm 10.34.3 (`frontend/.mise.toml`): `pnpm install --frozen-lockfile && pnpm build`; leave `VITE_API_BASE_URL` unset for same-origin. Output: `frontend/dist`.
6. **Reverse proxy:** serve `frontend/dist`; route `/api/*` and `/health` to `127.0.0.1:8000`; all other paths fall back to `index.html` (deep links such as `/opportunity?id=…`); pass `X-Forwarded-For`; HTTPS only. Read timeout: one `POST /api/discover` runs up to 4 search calls in sequence, each allowed 240 s, plus at most 20 s of retry waits, so the strict upper bound is about 16.5 minutes; profile analysis and advisor chat allow `180 s` per LLM call (frontend client timeouts aligned to `195 s` in M3 to preserve the `15 s` margin above `GroqProvider`). Set the proxy timeout to the longest request the host allows (at least 600 s, ideally `1,020 s` to match `endpoints.ts`) and read the real durations from `duration_ms` in the DQ9 runs before tightening it.
7. **Migrations:** none. Sessions are in memory; a restart ends every session (users see the session-lost message and keep their answers).
8. **Health:** `GET /health` (outside every limit) for the platform check; `GET /api/status` shows the LLM chain availability and the configured limits.
9. **Verification after deploy (S5-5, user):** `/health` and `/api/status` OK; one real journey; per-IP limits work behind the proxy (S5-3); bundle grep for `gsk_` and `GROQ_API_KEY` is empty; the AI disclosure checked against Groq's current privacy and retention terms.
10. **S5-2:** run `backend/tests/test_safe_http.py` on the Linux host (DNS resolver and time limit), before release.

### 4.2 Fonts (Inter, Lora)

**Status 2026-11-29: self-hosted.** `frontend/public/fonts/` holds Inter 4.001 (variable, latin and latin-ext, 133 KB) and Lora 3.008 Italic (latin and latin-ext, 35 KB), downloaded from Google Fonts (`fonts.gstatic.com`), with `Inter-OFL.txt` and `Lora-OFL.txt` from the google/fonts repository. Family, style, version and weight axis were read from the files. `src/index.css` keeps the family names the screens use (`"Inter:Medium"`, etc.); `static.figma.com` is no longer referenced. Cyrillic, Greek and Vietnamese text falls back to the system font. The Inter file carries the full 100–900 weight axis (Google serves it whole); only 400, 500 and 600 are declared.

*(Historical pre-decision comparison evaluated on 2026-11-29 before self-hosting was approved and implemented in `frontend/public/fonts/` — retained for decision context):*

| Option | For | Against |
|---|---|---|
| Self-host *(selected & implemented)* | No third party sees visitors' IPs; works offline and behind strict CSP; stable | Bundled 4 woff2 files (Inter 400/500/600, Lora italic, SIL OFL) in `frontend/public/fonts/` (~168 KB total on disk) |
| Google Fonts or another CDN | One line; cached | Visitor IPs sent to a third party (a GDPR concern in the EU); external dependency |
| Keep `static.figma.com` | No work | Not a public CDN: no stability or usage guarantee, may stop serving or block cross-origin use; visitor IPs sent to Figma |

### 4.3 Other findings

- Transitive drift fixed 2026-11-29 *(historical baseline; backend suite now has 992 tests)*: `fastapi 0.142.2` declares only `starlette>=0.46.0` (no upper bound), so a clean install took starlette 1.10.0 and anyio 4.16.0 instead of the tested 1.7.0 / 4.15.1 (the suite passed on both). `backend/constraints.txt` records the exact tested environment (`pip freeze`); `requirements-dev.txt` applies it with `-c`; production installs with `-c constraints.txt`. `requirements.txt` (protected) was not changed again. Verified on `2026-11-29`: clean production venv resolved the tested versions; clean dev venv equaled the tested venv; 873 tests passed. To upgrade later: change the pins, rerun the suites, regenerate the file with `pip freeze`.
- Pinned locally `2026-11-29` *(unpublished in Git; excluded protected S1 file)*: `backend/requirements.txt` pins every direct dependency on disk (`fastapi==0.142.2`, `uvicorn==0.54.0`, `pydantic==2.13.5`, `httpx==0.28.1`, `python-dotenv==1.2.4`, `dnspython==2.9.2`) with `pytest` moved to `backend/requirements-dev.txt`, and remains local-only (` M backend/requirements.txt`, not published in M2.5 or M3) until explicitly authorized. `httpx` stays in `requirements.txt` although only tests use it (TestClient); moving it is a separate decision. Tested versions on `2026-11-29`: fastapi 0.142.2, starlette 1.7.0, uvicorn 0.54.0, pydantic 2.13.5, httpx 0.28.1, python-dotenv 1.2.4, dnspython 2.9.2, pytest 9.1.1.
- 503 `analysis_unavailable` and `advisor_unavailable` return `detail.reason` (provider error text, at most 300 characters) to the browser. The texts are built from status codes and model names, with no key; a parse failure may quote model output derived from the user's own answers. Low risk; can be reduced to an error category.
- FastAPI warns that `@app.on_event("startup")` is deprecated; it still works on the tested version.
- Tooling: `pnpm exec vitest run <one file>` fails in `src/test/setup.ts` ("failed to find the current suite") while the full `pnpm test` passes. Use `pnpm test`; no product impact.

## 5. Publication strategy and commit plan (`2026-11-29` historical preparation snapshot — superseded by M2.5 & M3)

**Historical Git state (`2026-11-29`; superseded by M2.5 `39` commits & M3 `10` commits merged to `origin/main` `d4251883`, leaving only local-only `backend/requirements.txt`):** branch `feat/screen-13-recover-and-continue`, HEAD `9d8375c`, tree identical to `origin/main` `3cbbe07` (PR #19 merged); local `main` behind `origin/main`. 154 uncommitted files (56 modified, 98 untracked), nothing staged. Inventory: Appendix A.

**Recommendation: one PR.** `backend/app/main.py`, `schemas.py`, `sessions.py`, `frontend/src/api/types.ts` and `App.tsx` interleave S2, B1–B8, DQ1–DQ8 and F/R changes, and the frontend contract fixtures are generated by a backend test, so a backend-only or frontend-only PR fails its own tests.

Steps for the user (none run by Claude):
1. `git fetch origin`, then `git switch -c release/phase2b-integration` (working tree kept; base = `origin/main`).
2. Check `git status` against Appendix A; no `.env`, `node_modules`, `dist`, `.venv` or `__pycache__` appears.
3. Run the checks in `CLAUDE.md`, then commit, push and open the PR against `main`.

**Commit plan** (one branch; titles ≤ 72 characters, no tool attribution). Commits 1 and 2 must land together for the tests to pass; `index.css` needs hunk staging (`git add -p`) to separate commits 5 and 6.

| # | Title | Files |
|---|---|---|
| 1 | `feat(backend): phase 2B contract, limits and discovery quality` | `backend/` except `requirements*.txt`; `.env.example` |
| 2 | `feat(frontend): bind screens to the API with a session pipeline` | `frontend/` except `public/fonts/`, `scripts/` and the font and cursor hunks of `src/index.css` |
| 3 | `build(backend): pin dependencies and split dev requirements` | `backend/requirements.txt`, `backend/requirements-dev.txt` |
| 4 | `docs: execution plan, log, architecture and release readiness` | `docs/`, `README.md`, `CLAUDE.md` |
| 5 | `feat(ui): self-host Inter and Lora fonts` | `frontend/public/fonts/`, `@font-face` hunk of `src/index.css` |
| 6 | `fix(ui): show pointer cursor on clickable elements` | cursor hunk of `src/index.css`, `frontend/scripts/check-cursor.mjs` |

Line endings: every file touched on 2026-11-29 is LF, UTF-8 without BOM; 50 older files are CRLF in the working copy (consistent, never mixed). `core.autocrlf=true` stores LF, so the commits are unaffected.

## Appendix A — Historical `2026-11-29` Uncommitted Inventory (154: 56 modified, 98 untracked, 0 staged — published in M2.5/M3 except `backend/requirements.txt`)

`M` modified, `??` untracked. **new today** / *changed today* mark 2026-11-29 work; everything else predates this session (S1–S4 work recorded in `EXECUTION_LOG.md`). Generated from `git status --porcelain -uall`.

### S1 fetch safety (protected files) (8)

- `M` `backend/app/discovery/ofy.py`
- `??` `backend/app/net/__init__.py`
- `??` `backend/app/net/safe_http.py`
- `M` `backend/app/verification/fetcher.py`
- `??` `backend/requirements-dev.txt` — **new today**: pytest moved out of production requirements (user decision 6)
- `M` `backend/requirements.txt` — *changed today*
- `??` `backend/tests/test_safe_http.py`
- `M` `backend/tests/test_verification_sources.py`

### S2 limits, slots, error envelope (7)

- `??` `backend/app/errors.py`
- `??` `backend/app/limits.py`
- `??` `backend/tests/test_error_envelope.py`
- `??` `backend/tests/test_errors.py`
- `??` `backend/tests/test_limits.py`
- `??` `backend/tests/test_limits_api.py`
- `??` `backend/tests/test_slots.py`

### B1–B8, R1 backend contract (10)

- `??` `backend/app/discovery/selection.py`
- `M` `backend/app/sessions.py`
- `M` `backend/tests/test_api.py`
- `??` `backend/tests/test_contract_fixtures.py` — *changed today*
- `??` `backend/tests/test_profile_contract.py`
- `??` `backend/tests/test_results_snapshot.py`
- `??` `backend/tests/test_retrieval.py`
- `??` `backend/tests/test_selection.py`
- `??` `backend/tests/test_session_lifecycle.py`
- `??` `backend/tests/test_verify_merge.py`

### DQ1–DQ9 discovery quality (34)

- `M` `backend/app/advisor/chat.py` — *changed today*
- `M` `backend/app/advisor/context.py`
- `??` `backend/app/analysis/objectives.py`
- `M` `backend/app/discovery/base.py`
- `M` `backend/app/discovery/dedupe.py`
- `??` `backend/app/discovery/extraction.py`
- `M` `backend/app/discovery/groq_search.py`
- `M` `backend/app/discovery/queries.py`
- `M` `backend/app/matching/matcher.py` — *changed today*
- `M` `backend/app/matching/normalize.py`
- `M` `backend/app/matching/ranking.py`
- `M` `backend/app/matching/scoring.py`
- `??` `backend/tests/fixtures/discovery/broken_json_response.txt`
- `??` `backend/tests/fixtures/discovery/citations_response.txt`
- `??` `backend/tests/fixtures/discovery/structured_response.txt`
- `??` `backend/tests/fixtures/discovery/text_response.txt`
- `M` `backend/tests/test_advisor_2g.py`
- `??` `backend/tests/test_advisor_discovery_context.py` — *changed today*
- `??` `backend/tests/test_candidate_extraction.py`
- `M` `backend/tests/test_discovery_2b.py`
- `??` `backend/tests/test_discovery_provenance.py`
- `??` `backend/tests/test_dq7_review_fixes.py` — **new today**: tests for the approved DQ7 fixes A1–A3 and the A1 regression
- `??` `backend/tests/test_dq8_fallback.py`
- `??` `backend/tests/test_dq9_three_objective_journey.py` — **new today**: DQ9 simulated three-objective journey + W1/W2 wording + report tool
- `M` `backend/tests/test_matching_ranking_api.py`
- `??` `backend/tests/test_objectives.py`
- `??` `backend/tests/test_provider_errors_instrumentation.py`
- `??` `backend/tests/test_queries_objectives.py`
- `??` `backend/tests/test_selection_matching_dq5.py`
- `??` `backend/tools/__init__.py` — **new today**: package marker for backend.tools
- `??` `backend/tools/dq9_report.py` — **new today**: read-only DQ9 evidence tool (loopback GETs, no Groq)
- `??` `frontend/src/screens/parts/advisor.tsx`
- `??` `frontend/src/test/fixtures/api/advisor_chat.json` — *changed today*
- `??` `frontend/src/test/fixtures/api/advisor_history.json`

### Backend pipeline shared by several packages (14)

- `M` `backend/app/analysis/profile_analyzer.py`
- `M` `backend/app/config.py`
- `M` `backend/app/llm/base.py`
- `M` `backend/app/main.py`
- `M` `backend/app/planning/generator.py`
- `M` `backend/app/reporting/generator.py` — *changed today*
- `M` `backend/app/schemas.py`
- `M` `backend/app/verification/extract.py`
- `M` `backend/app/verification/pipeline.py`
- `M` `backend/tests/conftest.py`
- `M` `backend/tests/test_planning_2f.py`
- `M` `backend/tests/test_profile_analyzer.py`
- `M` `backend/tests/test_reporting_2e.py`
- `M` `backend/tests/test_verification_pipeline_api.py`

### F1 API layer, tooling and contract fixtures (26)

- `M` `frontend/package.json`
- `M` `frontend/pnpm-lock.yaml`
- `??` `frontend/src/api/client.test.ts`
- `??` `frontend/src/api/client.ts`
- `??` `frontend/src/api/contract.test.ts`
- `??` `frontend/src/api/endpoints.ts`
- `??` `frontend/src/api/types.ts`
- `??` `frontend/src/test/fakeApi.ts`
- `??` `frontend/src/test/fixtures/api/action_plan.json`
- `??` `frontend/src/test/fixtures/api/discover.json`
- `??` `frontend/src/test/fixtures/api/error_busy.json`
- `??` `frontend/src/test/fixtures/api/error_rate_limited.json`
- `??` `frontend/src/test/fixtures/api/error_session_not_found.json`
- `??` `frontend/src/test/fixtures/api/error_stale_generation.json`
- `??` `frontend/src/test/fixtures/api/error_validation.json`
- `??` `frontend/src/test/fixtures/api/match.json` — *changed today*
- `??` `frontend/src/test/fixtures/api/profile.json`
- `??` `frontend/src/test/fixtures/api/report.json` — *changed today*
- `??` `frontend/src/test/fixtures/api/session_created.json`
- `??` `frontend/src/test/fixtures/api/session_summary.json`
- `??` `frontend/src/test/fixtures/api/verify_one.json`
- `??` `frontend/src/test/setup.ts`
- `M` `frontend/src/vite-env.d.ts`
- `M` `frontend/tsconfig.json`
- `M` `frontend/vite.config.ts`
- `??` `frontend/vitest.config.ts`

### F2 session state, pipeline, router (13)

- `??` `frontend/src/App.test.tsx`
- `M` `frontend/src/App.tsx`
- `??` `frontend/src/forms/profile.test.ts`
- `??` `frontend/src/forms/profile.ts`
- `M` `frontend/src/main.tsx`
- `??` `frontend/src/navigation.ts`
- `??` `frontend/src/session/SessionContext.tsx`
- `??` `frontend/src/session/pipeline.test.ts` — *changed today*
- `??` `frontend/src/session/pipeline.ts` — *changed today*
- `??` `frontend/src/session/rerun.test.ts`
- `??` `frontend/src/session/rerun.ts`
- `??` `frontend/src/session/state.test.ts`
- `??` `frontend/src/session/state.ts`

### F3–F14, R3–R4, S4-6 screens and UI (27)

- `??` `frontend/src/copy.ts`
- `M` `frontend/src/index.css` — *changed today*
- `M` `frontend/src/screens/17175.tsx`
- `M` `frontend/src/screens/17249.tsx`
- `M` `frontend/src/screens/17333.tsx`
- `M` `frontend/src/screens/17407.tsx`
- `M` `frontend/src/screens/17594.tsx`
- `M` `frontend/src/screens/17993.tsx`
- `M` `frontend/src/screens/18160.tsx`
- `M` `frontend/src/screens/18376.tsx` — *changed today*
- `M` `frontend/src/screens/18615.tsx`
- `M` `frontend/src/screens/18730.tsx`
- `M` `frontend/src/screens/18870.tsx`
- `M` `frontend/src/screens/18992.tsx`
- `??` `frontend/src/screens/Guide.test.tsx`
- `??` `frontend/src/screens/Mission.test.tsx`
- `??` `frontend/src/screens/Review.test.tsx`
- `??` `frontend/src/screens/Start.test.tsx`
- `??` `frontend/src/screens/parts/analysis.tsx`
- `??` `frontend/src/screens/parts/answers.tsx`
- `??` `frontend/src/screens/parts/detail.tsx` — *changed today*
- `??` `frontend/src/screens/parts/edit.tsx`
- `??` `frontend/src/screens/parts/plan.tsx` — *changed today*
- `??` `frontend/src/screens/parts/profile.tsx` — *changed today*
- `??` `frontend/src/screens/parts/scout.tsx` — *changed today*
- `??` `frontend/src/screens/results.test.tsx`
- `??` `frontend/src/ui/report.tsx` — *changed today*

### Fonts and UI checks (2026-11-29) (7)

- `??` `frontend/public/fonts/Inter-OFL.txt` — **new today**: SIL OFL 1.1 for Inter
- `??` `frontend/public/fonts/Lora-OFL.txt` — **new today**: SIL OFL 1.1 for Lora
- `??` `frontend/public/fonts/inter-latin-ext.woff2` — **new today**: self-hosted Inter (user decision 5)
- `??` `frontend/public/fonts/inter-latin.woff2` — **new today**: self-hosted Inter (user decision 5)
- `??` `frontend/public/fonts/lora-latin-ext.woff2` — **new today**: self-hosted Lora Italic (user decision 5)
- `??` `frontend/public/fonts/lora-latin.woff2` — **new today**: self-hosted Lora Italic (user decision 5)
- `??` `frontend/scripts/check-cursor.mjs` — **new today**: pointer-cursor check over all routes (CDP, no dependency)

### Docs and configuration (8)

- `M` `.env.example`
- `??` `CLAUDE.md`
- `M` `README.md`
- `M` `docs/ARCHITECTURE.md`
- `??` `docs/DISCOVERY_IMPROVEMENT_PLAN.md`
- `??` `docs/EXECUTION_LOG.md` — *changed today*
- `??` `docs/EXECUTION_PLAN.md` — *changed today*
- `??` `docs/RELEASE_READINESS.md` — **new today**: release readiness, decisions, checklist, PR strategy

