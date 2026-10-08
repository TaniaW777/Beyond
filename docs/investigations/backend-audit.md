# Full Backend Audit — 2026-10-08 (pre-frontend readiness)

## 1. Verdict: READY WITH MINOR FIXES (one BLOCKER found and fixed in-audit)
## 2. Tests: 309/309 before audit → 310/310 after the blocker fix (regression added)

## 3. End-to-end pipeline
All transitions traced in code and exercised live (2A→2G through the real API).
Schemas are shared types end-to-end (ProfileAnalysis / VerifiedOpportunity /
OpportunityMatch / OpportunityReport / StrategicActionPlan); epistemic states
(stale/unknown/conflicting/unverified) verified preserved at every seam
(2C claims → 2D rows → 2E entries → 2F reminders/next-steps → 2G context).

## 4. Discovery
Primary Groq live-verified (status=success, fallback_used=false). Fallback
trigger verified to fire ONLY on provider/quota failure (empty success stays
no_candidates); OFY results labeled curated_source, unverified, entering the
same 2C pipeline; URL-dedup across sources; bounded queries (default 4,
API-capped), bounded OFY posts (≤8) with a single 30s 403-backoff (bounded);
link filtering excludes social/affiliate/shorteners/tracking. No unbounded
loop path found. Stale opportunities surfaced as stale by 2C, never as current.

## 5. LLM resilience
Chain 120b→20b→qwen (one shared GROQ_API_KEY — documented limitation: the
tiers share one account quota). Failure classification (401/403 fail-fast;
malformed-200 and transport recoverable; programming errors propagate) and
bounded backoff (1s/2s, ≤2 retries/provider, injectable sleep) verified in
code and tests; live E2E showed a natural 120b→20b failover answering 2G.
Secrets never in trails/status/errors (tested).

## 6. Verification/evidence — sound
Official-source preference by domain/TLD/path classification; secondary and
aggregator sources capped at UNVERIFIED; funding/eligibility/deadline claims
require verbatim snippets; conflicts preserved; stale past-cycle dates never
recycled; unknowns never invented. No path found where an unverified claim
becomes verified-looking.

## 7. Matching/ranking — sound and deterministic
unknown≠supported, unknown≠rejection, scholarship≠fully-funded, nationality
never inferred, field mismatch respected, month-year graduation timing,
evidence-only compatibility with separate confidence, prestige/search position
absent from the ranking key. Ranking consumed unchanged by 2E/2F.

## 8. Reporting/action-plan — personalized, deterministic
Report entries and plan actions trace to profile/match data (live E2E: plan's
first immediate priority correctly targeted the report's stale-deadline
opportunity). One BLOCKER fixed: unmapped 2A gap areas crashed plan generation
with an unhandled 500 (regression test added).

## 9. Advisor chat — sound
Correct session context (all phases), epistemic framing, DATA delimiters,
bounded history recorded only after success, id guard, no discovery/
verification/scoring, clean 503 on exhaustion. Live answers cited the correct
candidate id and mirrored report/plan evidence.

## 10. Privacy/session — verified by grep + code
No accounts/auth; in-memory session store only; no file/DB writes anywhere in
app/ (grep-verified: no logging, no persistence calls); secrets env-only and
never serialized; missing/expired sessions 404 safely; everything dies with
the session.

## 11. API
12 endpoints audited: /health, /api/status, /api/session (POST/DELETE),
/api/session/{id}/analysis (GET), /api/profile, /api/discover, /api/verify,
/api/match (dual-shape), /api/report, /api/action-plan, /api/advisor/chat.
Prerequisite chains produce phase-named 400s; provider failures produce safe
503s; no misleading success shapes found (partial discovery reports
partial/fallback statuses explicitly).

## 12. Live end-to-end (one controlled run + one minimal 2A/2B record)
2A on gpt-oss-120b; 2B success (live Groq, no fallback; an earlier attempt
honestly hit the both-providers-failed state and was retried after a pause);
1 candidate → 2C verified (unverified overall, stale deadline preserved) →
2D ranked (93/75, potentially_eligible, expired_prep_target) → 2E report
(stale deadline + unverified funding carried) → 2F plan (first priority =
monitor next cycle for that opportunity) → 2G two grounded answers citing c1
via gpt-oss-20b (natural chain failover). No secrets exposed.

## 13. Findings
| Severity | Issue | Evidence | Action |
|---|---|---|---|
| A/BLOCKER | 2F crashed (unhandled 500) on unmapped 2A gap areas | live E2E traceback (planning/generator.py GapAction action=None) | FIXED: conservative skip + regression test (310/310) |
| B/IMPORTANT | Advisor/chat and 2A lost the user's typed input on 503 (client must retype) | code inspection | frontend concern; note for API consumers (documented) |
| C/MINOR | Stale module docstring in main.py ("no LLM-calling endpoint yet") | line ~327 | removed in fix commit |
| C/MINOR | OFY first-live-minute burst 403s can make fallback fail when invoked immediately after heavy traffic | live E2E first attempt | bounded 30s backoff exists; acceptable |
| D/OBS | Single Groq account = shared quota across all 3 chain tiers | architecture docs + audit | documented; Cloudflare/OpenRouter remain future work |
| D/OBS | 2A analysis variance between runs (upstream LLM) changes downstream scores between sessions | Phase 0.5 + E2Es | expected; per-session determinism holds |

## 15. Recommendation
Proceed to frontend implementation. Backend verdict: READY WITH MINOR FIXES
(blocker resolved in-audit; remaining items are B/C/D, none blocking).
