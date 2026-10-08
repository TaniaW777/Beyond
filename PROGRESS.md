# BEYOND — Phase 0: Dynamic Discovery Feasibility Experiment

**Date of experiments:** 2026-10-05 · **Cost:** $0 · **Accounts created:** none

## Objective

Determine whether Beyond can (a) obtain compliant zero-cost web-search access,
(b) discover real, lesser-known opportunities beyond any predefined registry,
(c) retrieve their official pages, and (d) extract accurate, quote-backed details.

---

## Existing Findings (carried from prior phases; repo was empty at start)

- Google Custom Search JSON API: 100 free queries/day documented; needs user-created
  API key + engine ID (no card per docs). NOT execution-verified by the agent
  (agent cannot create accounts) — this phase's key remaining unknown.
- Cloudflare Workers AI 10k Neurons/day; Groq free tier no-card; Render free 750h/mo.
- Prior fetch tests: 4/6 from-memory official URLs 404'd; DDG html endpoint serves CAPTCHA.

## Search Access (tested this phase)

| Mechanism | Result | Verdict |
|---|---|---|
| GDELT DOC API (keyless) | HTTP 429 on 4/4 attempts incl. after pauses | Unusable from this egress IP |
| DuckDuckGo html | Anti-bot CAPTCHA (prior test) | Rejected (blocked + ToS) |
| Common Crawl CDX | Works (correct collection id `CC-MAIN-2026-39`), keyless | URL lookup only — **not keyword search** |
| Internet Archive CDX | Works, keyless | URL lookup only — not discovery |
| Wikipedia/Wikidata API | Works: "Ashinaga" → entity Q11257394 → P856 official site | **Org→official-domain tracing works, free** |
| Domain robots.txt + sitemap.xml | Works (helsinki.fi); sitemaps are nested indexes | Page-location on a known domain, compliant |
| Mojeek API | Paid only | Rejected |
| Google CSE / Brave | Require user-created keys; not testable by agent | **Pending user action** |

**Conclusion:** no keyless, compliant, keyword-search API exists. Google CSE
(100 q/day free) remains the only viable discovery backbone; its real access must
be verified with a user-created key.

## Experiment Setup

**Test profile (fixture, no storage):** Kenyan BSc-CS final-year student, strong
grades, hackathon win, TA experience; goal = fully funded Master's in AI/ML/data
science abroad; needs tuition + living costs; open to scholarships, fellowships,
summer schools.

**Reference set (baseline research, kept out of queries):**
1. AIMS Master's scholarships / AI for Science Master's (Google DeepMind) — aims-network.org, ai.aims.ac.za
2. Stellenbosch University DeepMind postgraduate scholarships — sun.ac.za (news page)
3. AI4D scholarships (IDRC/ACTS) — ai4d.acts-net.org
4. VLIR-UOS ICP Connect scholarships — vliruos.be
5. Data Science Africa summer school/fellowships — datascienceafrica.org

**Discovery execution note (important):** queries were profile-derived and never
named the organizations. The search *provider* was the orchestrating agent's
Google-backed web-search tool used as a **stand-in for the Google CSE API**
(because a CSE key requires user account creation). Pipeline steps after search
(query → triage → official-page identification → HTTP fetch → extraction) were
executed for real with curl/Python. 8 search calls ≈ 20–30 CSE-query equivalents.

## Measured Results

### A. Discovery recall: **4/5** (target ≥3)
- AIMS/AMMI/AI-for-Science: found organically (aggregators + official aims links).
- Stellenbosch DeepMind: found via news/aggregator mentions.
- VLIR-UOS: found (aggregators; official domain identifiable via tracing).
- DSA summer school: found, **with direct official URL in results**.
- AI4D: NOT found organically (only surfaced as a search-assistant suggestion) → not counted.

### B. Discovery breadth: **pass**
Results spanned ~15 domains; the large majority were aggregator/unknown domains
(applykite, scholardigger, mastersportal, learnviahub, scholar.africa,
globalsouthopportunities, ai-4ai.org…) — none in any predefined registry.

### C. Official-page retrieval: **3/5 reference opportunities retrieved from official sources** (target ≥2)
- datascienceafrica.org/dsa-summer-schools/summer-school-2026 — HTTP 200, 2.6s
- vliruos.be/en/scholarships — HTTP 200, 2.6s (funding + eligibility + cycle info server-rendered)
- ai.aims.ac.za + aims-network.org — HTTP 200 both
- Stellenbosch: exact current official page NOT resolved (only a 2021 news item on
  www0.sun.ac.za; programme may be discontinued) → **failure case, honestly recorded**
- AI4D: n/a (not recalled)

### D/E. Extraction & verification: **2–3/5 with quote-backed key details** (target ≥2)
Verbatim quotes extracted from fetched official pages:
- VLIR-UOS funding: "VLIRUOS ICP Connect scholarships cover tuition fees, travel,
  insurance and living expenses"; eligibility: "applicants from 29 eligible
  countries in Africa, Asia and Latin America"; cycle: "call … open in mid-November 2026".
- AIMS funding: "fully funded scholarships covering tuition, accommodation, meals, and travel".
- AIMS AI-for-Science deadline: "deadline for the first round of the application
  process is 11:59 PM SAST on 6 March 2026"; eligibility: "open to students from across Africa".
- DSA deadline: "Application is open from: 26 Jan 2026 - March 15th 2026".
- DSA funding: NOT stated on page → must be labeled **unverified** (correct behavior demonstrated).
- **Zero fabricated claims** — everything marked verified has a fetched-source quote.

### F. Resource consumption
- Search: ~20–30 CSE-equivalent queries (fits 100/day → ~3–4 full runs/day).
- AI inference: extraction performed by the orchestrating model; **provider quota
  (Cloudflare/Groq) NOT exercised** — no account creatable by agent.
- Fetches: 4/4 official pages OK, 1.7–2.6s each, total wall-clock of experiment <10 min.

### G. Failure analysis
- GDELT throttle (IP-based) — do not depend on it.
- Aggregators dominate rankings; official pages often rank below them → the
  pipeline needs an explicit official-domain tracing step (Wikidata + domain
  heuristics + sitemap search) rather than trusting rank 1.
- Old news pages can outrank current programme pages (Stellenbosch) → date/context
  checks required; some discovered programs may be defunct.
- Some sites are JS-heavy (ai.aims.ac.za served only 3.1k chars of text — thin but
  sufficient here; others may not be).
- Link rot confirmed again (prior phase: 4/6 dead from-memory URLs).

## Zero-Budget Assessment
- Works free, verified: fetching, extraction, Wikidata tracing, CC/IA CDX lookups,
  static hosting of the pipeline itself.
- Works free but user-gated: Google CSE (key creation, free, no card per docs),
  Cloudflare Workers AI / Groq (account creation).
- Not achievable free: dependable multi-user search volume; guaranteed availability.

## Remaining Unknowns
1. **Google CSE real access** with a fresh project (activation flow, no-card
   confirmation, actual query execution) — agent could not create accounts.
2. Free-inference provider quota behavior under real Beyond-session load.
3. Extraction accuracy of a *small* model (Qwen3-8B class) vs. the orchestrating
   model used here.
4. Recall on truly long-tail opportunities (this reference set was mid-tail;
   n=5 is a small sample and the search leg was simulated, not CSE-native).

## Recommendation: **CONDITIONAL GO**
The full pipeline (query → discovery → official-page tracing → retrieval →
quote-backed extraction → unverified labeling) demonstrably works end-to-end at
$0. The single blocking uncertainty is executable access to a free search API,
which only the account owner (the user) can verify. Condition: user creates a
Google CSE key (free, ~10 minutes) and we re-run this exact experiment against
the live API before building the four features.

## Next Steps
1. User creates Google account → Programmable Search engine ("search entire web")
   + API key; share nothing into source control.
2. Re-run this experiment against live CSE (same reference set, same queries).
3. If recall ≥3/5 holds: begin Phase 1 (backend skeleton + discovery service).

## Status
- [x] Repository inspected (empty)
- [x] Keyless search-access tests
- [x] Reference set (5 opportunities)
- [x] Discovery run (recall 4/5, breadth pass)
- [x] Retrieval + quote-backed extraction (3/5, 2–3 with quotes)
- [x] Success-criteria evaluation → CONDITIONAL GO

---

# Phase 1 — Foundation (2026-10-06): COMPLETE, awaiting approval

Built (see docs/ARCHITECTURE.md): FastAPI backend with config/env validation,
session-only in-memory storage (TTL, no persistence), LLM provider abstraction
with failover chain (Groq gpt-oss-120b → 20b → qwen3.8-27b wired; Cloudflare/
OpenRouter slots designed but deliberately unwired), discovery provider
abstraction (Groq browser search with token-budget guard + user-links source +
explicit degraded state), verification abstraction (HTTP fetch + source
classification; quote-backed extraction = Phase 2), deterministic date-based
requirement/evidence matcher, minimal frontend stub. 32/32 tests pass (all
mocked). Git initialized, secrets excluded.

Intentionally NOT built: full discovery workflow, opportunity database, auth,
payments, analytics, background monitoring, weekly reports, agent orchestration,
full advisor chat, action planner.

Next (Phase 2, pending approval): first vertical slice — profile → live
discovery → official verification → requirement/evidence comparison → gap
analysis → preparation advice.

---

# Phase 2A — Brain: profile analysis (2026-10-07): COMPLETE

Amendment-compliant output contract implemented in `backend/app/analysis/profile_analyzer.py`
+ schemas: user_evidence / goals / constraints (typed, inferred-flagged) / profile_gaps /
profile_uncertainties / search_signals (null = not establishable, never guessed).
Endpoint: POST /api/profile/analyze (session-scoped, stored in session only),
GET /api/session/{id}/analysis. LLM chain gained provider exclusion so unparseable
output falls to the next provider, then a repair retry. Live-validated on
gpt-oss-120b: amendment's example profile yields exactly the required signals.
NOT built (per amendment): search, verification, requirement extraction, matching engine.
Tests: 40/40 passing (mocked) + 1 live smoke (not in suite).

---

# Phase 2A (full A–J commission) — 2026-10-07: COMPLETE

- POST /api/profile: structured ProfileInput (all fields optional), create-or-use
  anonymous session, session-only storage of profile+analysis, safe 503 on chain
  failure (chain status, no secrets/profile data). Old interim endpoint replaced.
- Analysis contract A–J implemented (schemas.ProfileAnalysis): snapshot, strengths,
  technical capabilities (fact/inference labeled, evidence_refs to field names),
  academic/leadership/professional sections with missing_information,
  career direction + coherence, competitive strengths, gaps with why_it_matters,
  preparation priorities linked to gaps. Pipeline fields retained
  (user_evidence/constraints/gaps/uncertainties/search_signals).
- Frontend: minimal Brain test interface (form → POST /api/profile → JSON analysis).
- Tests: 46/46 mocked pass. Real-Groq integration (3 analysis calls, no search):
  all succeeded on gpt-oss-120b, ~13s wall each, valid strict JSON, no fabrication
  detected; correct fact/inference labeling; gaps→priorities linked. NOT in test suite.

---

# Phase 2B — Eyes: discovery (2026-10-07): COMPLETE (backend branch)

SearchIntent contract, targeted query generation (7 theme families, per-run cap,
dedupe-safe), multi-query discovery through the single existing GroqSearchProvider
with Phase-B-boundary prompt (candidates only; funding/deadline text = unverified
raw context), cross-query deduplication with provenance, explicit DiscoveryStatus,
POST /api/discover (session + prior analysis required; session-only storage).
74/74 tests (28 new Phase 2B). Live run: intent sensible, queries targeted, real
search performed, candidate + provenance returned, mid-run 429 -> honest partial
status, budget accounting 12,034/200,000 tokens. Phase 2C (verification) NOT started.

---

# Phase 2C — Verification (2026-10-07): COMPLETE (backend branch)

Contracts (21 claim categories, Evidence, 9-way source classification, NOT_FOUND
status), evidence-based classification + conservative official-source resolution,
safe fetcher, page-text-grounded LLM extraction, deterministic claim evaluation
(deadline/funding/eligibility rules, conflict preservation, staleness),
VerificationService pipeline, POST /api/verify with stable session candidate ids
assigned by /api/discover. 145/145 tests (71 new). Live validation (2 candidates):
AIMS official page -> verbatim-quoted VERIFIED claims, fully_funded_indicated
scope, STALE previous-cycle deadlines (correct); DSA unknown-domain -> claims
capped UNVERIFIED, two CONFLICTING categories preserved. Phase 2D NOT started.

---

# Phase 2D — Matching, Compatibility & Ranking (2026-10-07): COMPLETE (backend branch)

Deterministic matching layer (no LLM in score path): RequirementMatcher (12
dimensions, epistemically conservative — missing info is UNKNOWN, never
SUPPORTED, never rejection), weighted compatibility + separate confidence
score (unknown excluded from both sides), eligibility incl. hard constraints
only on evidenced contradictions, funding-fit classification, deadline
actionability (expired = prep-target), fit-based deterministic ranking with
stable tie-breaks. /api/match dual-shape (legacy + session flow). 200/200
tests (55 new 2D). Live validation (bounded, no search; ~4 runs of 3 inference
calls each during fix verification): determinism verified across runs and
input order; AIMS scored 93-94/75-90 with honest expired_prep_target; DSA
100/35 potentially_eligible after fixes; three real bugs found and fixed by
live data (null-value conflicting claims, phrase-level field matching,
null degree level). Phase 2E NOT started.

---

# Phase 2E — Opportunity Report (2026-10-08): COMPLETE (backend branch)

Deterministic report generator (reporting/generator.py) + POST /api/report.
All factual fields copied/derived from 2A+2C+2D outputs; funding/deadline/
eligibility uncertainty preserved verbatim; rationale + strategy traceable to
match rows; evidence ids preserved for auditability. 224/224 tests (24 new).
Live validation (bounded, no discovery/search): preservation checks passed;
report readable and honest (AIMS 93/75 potentially_eligible future-cycle prep
target with stale-deadline note; funding honestly unknown that run). Phase 2F
(Action Plan) NOT started.

---

# Phase 2F — Strategic Action Plan (2026-10-08): COMPLETE (backend branch)

Deterministic action-plan generator (planning/generator.py, no LLM) + POST
/api/action-plan. Advice never presented as official requirements; unknowns ->
verification actions; stale deadlines -> cycle monitoring (no invented dates);
2D ranking authoritative; positioning/metrics evidence-grounded. 246/246 tests
(22 new). Live validation 2A→2C→2D→2E→2F: determinism + ranking preservation
asserted; plan concrete and grounded in actual evidence. Phase 2G NOT started.

---

# Phase 2G — Strategic Advisor Chat (2026-10-08): COMPLETE (backend branch)

Deterministic epistemic context builder + AdvisorService over the existing LLM
chain + POST /api/advisor/chat. Bounded session-only history; injection-safe
DATA delimiters; invented opportunity ids dropped; advice never presented as
verified fact; no discovery/verification/scoring/mutation. 270/270 tests (24
new). Live validation: 5 questions answered grounded (stale deadline correctly
answered 'not currently open' with no invented dates; uncertainties surfaced;
follow-up context worked); a provider rate-limit mid-run surfaced as the tested
clean 503 path and was retried after the window. Fallback/resilience hardening
NOT implemented.
