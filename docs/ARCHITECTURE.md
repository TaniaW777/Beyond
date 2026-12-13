# Beyond Architecture (Phase 1 foundation)

Two capabilities, strictly separated, able to work together:

- **Brain** — LLM inference (profile analysis, matching, reasoning, recommendations)
- **Eyes** — dynamic web discovery (finding real opportunities)

## Component map

```
FastAPI app (main.py)
 ├── LLMChain (llm/)                     BRAIN
 │    GroqProvider:openai/gpt-oss-120b   ← primary (quality-validated)
 │    GroqProvider:openai/gpt-oss-20b
 │    GroqProvider:qwen/qwen3.8-27b
 │    [future: Cloudflare, OpenRouter — add class + chain entry, no app changes]
 ├── DiscoveryService (discovery/)       EYES
 │    GroqSearchProvider (browser_search, budget-guarded)
 │    UserLinksSource (user-provided links, honestly labeled)
 │    → explicit degraded state when live search unavailable
 ├── HttpFetchVerifier (verification/)   TRUST
 │    candidate → fetch official page → claims stay UNVERIFIED until quote-backed
 └ └─ matching (matching/)               INTELLIGENCE
      requirement × evidence → match / potential_match / gap / uncertain /
      missing_evidence, each with reason + action_needed
```

## Decision records

1. **One LLM abstraction, provider-specific code only inside provider classes.**
   The chain is config-driven (`LLM_CHAIN` env); unknown provider entries fail
   fast at startup. Failover semantics: 429/unavailable → next provider; whole
   chain exhausted → `QuotaExhaustedError` → the honest "capacity exhausted" UX.
   Cloudflare/OpenRouter are intentionally NOT wired (not quality-tested; no keys).

2. **Bounded live search with an honest curated fallback.** Groq browser search is
   the only live search provider. On genuine unavailability/quota/budget exhaustion
   the run enters an explicit degraded/fallback state (`fallback_used`,
   `fallback_provider`, a status note and a report limitation). The Opportunities
   for Youth fallback supplies `curated_source` leads, never presented as live
   results. Candidate `source` values are `live_search | user_provided |
   curated_source`; `registry_booster` is reserved but has no producer (Q10).

3. **Discovery budget guard.** The provider tracks estimated tokens spent and
   refuses before over-spending (Groq's 200K/day is a rolling window — measured).

4. **Verification is mandatory downstream.** Discovery results are candidates,
   never facts. Phase 1 implements retrieval + source classification
   (official/secondary/unknown); quote-backed claim extraction is Phase 2. Nothing
   is ever promoted from UNVERIFIED without a verbatim quote.

5. **Sessions are memory + TTL + process lifetime.** No DB, no accounts, no
   persistence of profiles/chats. We claim nothing stronger than the code does.

6. **User data never goes to untested fallback providers** — only Groq is wired,
   and untested tiers will be added behind explicit config gates; sensitive data
   calls will stay on validated providers.

7. **Deterministic matcher first.** Date-based requirement matching is plain,
   auditable code (matching the spec example). Non-date requirements honestly
   return `uncertain` until the LLM-assisted matcher exists (Phase 2+).

8. **Secrets**: environment variables only; never logged, never serialized;
   `/api/status` exposes configuration shape, not values. A browser-like
   User-Agent is mandatory on Groq calls (measured: Cloudflare 1010 otherwise).

## Privacy enforcement points

- `sessions.py` — the only place user data lives; TTL sweep; process-local.
- No endpoint persists or logs profile contents.
- `.gitignore` excludes `.env` and experiment artifacts that may contain fetched
  personal-adjacent content.

## Capacity reality (measured, phase 0.5)

- Inference: ~10–15K tokens/full session → ~40–60 sessions/day across 3 models.
- Discovery: ~1–2 full discovery runs/day → rationed queue; degraded state
  beyond that. See `phase0.5/DISCOVERY_DECISION.md`.

## Phase 2A addendum — Brain output contract

`ProfileAnalysis` (schemas.py) is simultaneously the Brain's output and the input
contract for the later pipeline:

  ProfileAnalysis.search_signals -> search-intent generation (Eyes)
  ProfileAnalysis.user_evidence  -> matching engine (requirement vs evidence)
  ProfileAnalysis.constraints   -> eligibility matching + search filters
  ProfileAnalysis.profile_gaps  -> gap analysis + preparation advice
  ProfileAnalysis.profile_uncertainties -> uncertainty surfacing

Rules: inferred (non-literal) constraints carry explicitly_stated=false; signal
fields that cannot be established stay null; unparseable LLM output falls to the
next provider in the chain before a repair retry; persistent unparseability raises
AnalysisError (no degraded/fabricated profile). None of the downstream layers are
invoked in Phase 2A.

## Phase 2B addendum — Eyes: discovery flow

```
ProfileAnalysis (2A)
  → SearchIntent            (schemas.SearchIntent — profile-derived only, never invented)
  → QueryGenerator          (discovery/queries.py — themes: broad, lesser-known,
                             institutional, fellowship, geographic-only-when-justified,
                             funding-first, gap-driven; per-run cap, unique by construction)
  → DiscoveryService.discover_run  (through the ONE GroqSearchProvider)
  → cross-query dedup       (discovery/dedupe.py — normalized URL else name+org;
                             multi-query provenance kept in found_in_queries)
  → UNVERIFIED candidates   (OpportunityCandidate, session-only)
  → 2C verification (see Phase 2C addendum)
```

Candidates are UNVERIFIED at discovery time: funding/deadline/eligibility text
from search is raw context until 2C verification. Explicit DiscoveryStatus on
every run: success / partial / degraded / budget_exhausted / provider_unavailable /
no_candidates / search_busy / fallback_success / primary_failed_fallback_failed.
On genuine provider unavailability a curated `curated_source` fallback is used
and labelled; it is never presented as live search. Live-validated 2026-10-07: real run
returned partial status after a provider-side rolling-quota 429 mid-run, keeping
the first query's candidate with full provenance.

## Phase 2C addendum — Verification

```
UNVERIFIED OpportunityCandidate (2B)
  → source resolution        (classification.py — never fabricates URLs; records why)
  → source classification    (domain/TLD/path evidence only, 9 classes; never titles)
  → safe fetch               (fetcher.py — http/https, 30s, 750KB, final URL recorded)
  → grounded extraction      (extract.py — LLM strictly page-text-bound, verbatim snippets)
  → claim evaluation         (claims.py — deterministic: statuses, conflicts, staleness)
  → VerifiedOpportunity      (evidence list, unresolved, conflicts, stale_claims, overall)
```

Boundaries: DISCOVERY (2B) finds candidates; VERIFICATION (2C) establishes what
evidence supports; MATCHING (2D) compares requirements to the
user. Key rules: VERIFIED only from official-classified sources with explicit
verbatim snippets; recurring deadline language never becomes a date; past
deadlines are STALE (previous cycle) with no next-cycle inference; funding scope
from coverage wording only ('scholarship available' ≠ 'fully funded');
qualifiers preserved; conflicts keep every value and quote; candidates are
never discarded on failure. POST /api/verify (session-scoped candidate ids from
/api/discover). Session-only storage throughout. Live-validated 2026-10-07 on
ai.aims.ac.za (verified claims + correctly STALE 2026-cycle deadlines) and
datascienceafrica.org (correctly UNVERIFIED-capped, two honest conflicts).

## Phase 2D addendum — Matching, Compatibility & Ranking

```
ProfileAnalysis (2A) + VerifiedOpportunity (2C)
  → RequirementMatcher   (matching/matcher.py — 12 deterministic dimensions, no LLM)
  → scoring              (matching/scoring.py — weighted compatibility + confidence)
  → ranking              (matching/ranking.py — fit-based, stable, deterministic)
  → OpportunityMatch     (statuses, scores, strengths/risks/unknowns/gaps, reasons)
```

- **Statuses:** SUPPORTED / PARTIAL / CONTRADICTED / UNKNOWN / NOT_APPLICABLE per
  requirement; eligibility ELIGIBLE / POTENTIALLY_ELIGIBLE / INELIGIBLE / UNKNOWN
  (only evidenced contradictions produce INELIGIBLE; unknown never rejects).
- **Scores:** compatibility = weighted result over KNOWN dimensions only
  (UNKNOWN/NOT_APPLICABLE excluded from numerator and denominator); confidence =
  percentage share of total weight (`TOTAL_WEIGHT = 105`) actually evaluable,
  normalized as `round(100 * known_weight / TOTAL_WEIGHT)`. (0,0) for
  fully-unknown — never a false positive. Weights: degree 20, field 20, career
  15, eligibility 15, funding 15, deadline 5, research 5, professional 5,
  leadership 5.
- **Deadlines:** past/stale = EXPIRED_PREP_TARGET — never ranked as immediately
  actionable, never converted to an inferred next-cycle date.
- **Funding:** verified coverage wording only; 'scholarship available' ≠
  'fully funded'; conflicts preserved as uncertainty.
- **Fields:** controlled relatedness groups incl. phrase matching (CS/AI/ML/DS
  related; CS↔Medicine never matches via an AI mention). Nationality never
  inferred from university/language/name.
- **Ranking key:** eligibility viability → actionability → compatibility →
  funding (when required) → career alignment → confidence → stable candidate_id
  tie-break. Prestige/search position never enter. Output is an evidence-based
  fit estimate, NOT guaranteed eligibility.
- **API:** POST /api/match accepts {session_id, opportunity_ids?} (requires 2A
  analysis + 2C verification in-session) or the legacy Phase-1 demo shape.

## Phase 2E addendum — Opportunity Report

```
Profile → 2A Profile Analysis → 2B Discovery → 2C Verification
        → 2D Matching + Ranking → 2E Opportunity Report → 2F/2G implemented
```

Pure reporting/synthesis: consumes the session's ProfileAnalysis (2A),
VerifiedOpportunity (2C) and ranked OpportunityMatch (2D). Fully deterministic —
no LLM, no discovery, no verification, no re-ranking, no invented facts.
Preserved exactly: ranking, scores, confidence, eligibility, actionability,
funding taxonomy, deadline staleness, evidence ids, source URLs, conflicts.
Funding is rendered strictly from the evidence taxonomy ("could not be verified"
/ "conflicting" / verified quote); stale deadlines carry an explicit
"no future deadline was inferred" note; unknown eligibility is never turned into
rejection. Rationale and application strategy (emphasize / prepare / verify) are
template-derived from actual match rows and clearly advice, not verified
requirements. POST /api/report (session + 2A+2C+2D prerequisites, optional id
selection, session-only storage). Live-validated 2026-10-08.

## Phase 2F addendum — Strategic Action Plan

```
Profile → 2A Analysis → 2B Discovery → 2C Verification → 2D Matching/Ranking
        → 2E Opportunity Report → 2F Strategic Action Plan
        → 2F/2G advisor and frontend implemented
```

Deterministic planning layer (planning/generator.py, no LLM) over the 2A analysis
+ 2E report (which carries the 2C/2D evidence). Sections: overview (evidence note
+ advice-vs-requirement disclaimer), immediate priorities (critical→low, urgency/
relevance/uncertainty-reduction driven), 30-day and 3–6-month plans, application
preparation (recommended_preparation vs verified_requirement — never conflated),
gap actions (known_gap / unknown / contradicted / stale; unknowns are verification
actions, not deficiencies), skill development tied to actual gaps, portfolio
actions grounded in existing evidence, networking without fabricated names,
evidence-based positioning, process/readiness success metrics (no outcome
promises), per-opportunity next steps respecting evidence state (stale → monitor
next cycle, never inferred dates; actionable → prepare for the verified deadline),
verification reminders. POST /api/action-plan (full 2A→2E prerequisite chain,
phase-named 400s, id selection preserving 2D order, session-only). Live-validated
2026-10-08 with determinism + ranking-preservation assertions.

## Phase 2G addendum — Strategic Advisor Chat

```
Profile → 2A → 2B → 2C → 2D → 2E → 2F → 2G Advisor Chat
→ fallback hardening / backend audit / frontend implemented
```

**2G is a strategic advisor, not a live web researcher.** It consumes the
session's 2A–2F outputs via a deterministic context builder (advisor/context.py):
compact (<14k chars) structured serialization preserving epistemic state
verbatim (stale/unknown/conflicting/potentially_eligible never upgraded),
wrapped in DATA-only delimiters with explicit anti-injection framing — source
text, snippets, and user messages can never act as instructions.

AdvisorService (advisor/chat.py) uses the EXISTING LLM chain only. The system
prompt encodes the epistemic rule set (UNKNOWN≠FALSE, STALE≠CURRENT,
SCHOLARSHIP≠FULLY_FUNDED, POTENTIALLY_ELIGIBLE≠ELIGIBLE, RECOMMENDED≠OFFICIAL,
no invented facts/dates/scores, no claimed web access). Structured JSON
responses (answer/considerations/facts_used/uncertainties/next_steps/referenced
ids/disclaimer) with repair + provider exclusion; invented opportunity ids are
dropped with an explicit note. Conversation history: session-only, bounded to
10 messages x 1500 chars, trimmed oldest-first, recorded only after successful
responses. No discovery, verification, scoring, or mutation of stored outputs.

POST /api/advisor/chat {session_id, message (1–2000 chars), opportunity_id?}:
404 session, phase-named 400 prerequisites (full 2A–2F chain), 400 message/
opportunity validation, safe 503 on provider failure (no fabricated responses).
Live-validated 2026-10-08 (5 questions incl. follow-up, uncertainty, stale
deadline; epistemic checks passed; provider rate-limit handled as tested 503).

## Discovery fallback — Opportunities for Youth (2026-10-08)

```
SearchIntent → Groq Browser Search (PRIMARY) ── success → candidates → 2C
                        │ quota / provider failure / unavailable
                        ▼
              Opportunities for Youth (FALLBACK, curated_source)
                        → candidates → the SAME Phase 2C verification
```
Trigger: ONLY genuine primary unavailability — never an empty-but-successful
search (that stays NO_CANDIDATES). Explicit statuses: `fallback_success` /
`primary_failed_fallback_failed`, plus `fallback_used`/`fallback_provider` in
the /api/discover response so fallback results are never presented as live
Groq search. OFY is a DISCOVERY SOURCE, not an authority: candidates carry
source="curated_source", external links are official_url_hint only, and every
deadline/funding/eligibility claim remains unverified until 2C says otherwise.
Bounded retrieval (≤8 posts, gentle pacing, single 30s-backoff retry on the
live-observed 403 burst-rate-limit). Dedup: the existing cross-source
normalization applies unchanged.
