# LLM Provider Chain Audit — 2026-10-08 (AUDIT ONLY, no code changes)

## 1. Executive summary
The "hierarchy" Groq-120b → Groq-20b → Groq-Qwen → Cloudflare → OpenRouter is
**partially implemented**: the first three runtimes exist and fail over
automatically **within Groq**; Cloudflare and OpenRouter are **not implemented
at all** and cannot even be configured (chain entries for them fail fast at
startup by design). All LLM consumers (2A analyzer, 2C evidence extractor, 2G
advisor) share one `LLMChain` instance, so fallback is uniform. Failure
handling is safe (no fabricated content, clean 503s), but several resilience
gaps exist: permanent errors (401/403) are retried across the chain, no
time-based retry anywhere (fall-through only), and a single 429 storm on the
shared Groq account exhausts all three tiers simultaneously since they share
one key and one quota.

## 2. Actual current LLM architecture
One chain, three consumers (a fourth discovered during audit: **Phase 2C's
evidence extractor also uses the chain**):
- 2A: `POST /api/profile` → `ProfileAnalyzer.analyze()` → `LLMChain.complete(json_mode=True)`
- 2C: `VerificationService` → `EvidenceExtractor.extract()` → `LLMChain.complete(json_mode=True)`
- 2G: `POST /api/advisor/chat` → `AdvisorService.chat()` → `LLMChain.complete(json_mode=True)`

Chain construction: `main.py:52` `build_chain_from_config(settings.llm_chain, settings.groq_api_key)`
→ default `LLM_CHAIN` = `groq:openai/gpt-oss-120b, groq:openai/gpt-oss-20b, groq:qwen/qwen3.8-27b`
(3 × `GroqProvider` sharing ONE `GROQ_API_KEY`). The chain is a plain
ordered list; failover happens per-request inside `LLMChain.complete()`.

## 3–4. Provider-by-provider status
| Provider | Implemented | Configured | Instantiated | Callable | In auto-fallback | Unit tests | Live-tested |
|---|---|---|---|---|---|---|---|
| Groq gpt-oss-120b | yes | yes (default chain[0]) | yes | yes | yes (primary) | yes (mocked) | yes (Phases 0.5, 2A–2G live validations) |
| Groq gpt-oss-20b | yes | yes (chain[1]) | yes | yes | yes | yes (mocked) | yes (Phase 0.5 A–E) |
| Groq qwen3.8-27b | yes | yes (chain[2]) | yes | yes | yes | yes (mocked) | yes (Phase 0.5 A–E; hit its 1K OTPM cap) |
| Cloudflare Workers AI | **NO** | **NO** (no env vars exist) | no | no | **NO** | no | no |
| OpenRouter :free | **NO** | **NO** | no | no | **NO** | no | no |

`build_chain_from_config` raises `ValueError` on any non-`groq` entry
("Cloudflare/OpenRouter are planned but not wired yet") — fail-fast, so they
cannot silently appear in a runtime chain.

## 5. Failure behavior matrix (per request, per provider in order)
| Condition | Classified as | Falls to next provider? | Failure preserved? | User gets |
|---|---|---|---|---|
| HTTP 429 | RateLimitError | yes | yes (error_trail) | next provider's answer, or 503 |
| HTTP 401 / 403 | ProviderUnavailableError | **yes — permanent errors retried across all 3 tiers (same key!)** | yes | 503 after full exhaustion |
| HTTP 500+ | ProviderUnavailableError | yes | yes | 503 |
| Connection timeout (180 s) / error | ProviderUnavailableError | yes | yes | 503 |
| Malformed JSON from provider | `json.loads` raises → uncaught → **crashes `complete()` call stack? No — it propagates as raw exception NOT in (RateLimit, ProviderUnavailable) → escapes `LLMChain` entirely** | **NO — unhandled exception type** | — | unhandled 500 (gap) |
| Valid HTTP, malformed/empty model output | `ProviderUnavailableError("groq malformed response")` (KeyError/IndexError) | yes | yes | 503 |
| Empty `content` | returns `content=""` → treated as SUCCESS by chain; callers' parsers then fail as malformed output → their repair/fallback logic | partially | yes | parse-failure path |
| Schema validation failure (caller side) | caller `_ParseFailure` | callers exclude provider + retry once with repair prompt, then next provider | yes | AnalysisError → 503 |
| Missing API key | `available() == False` → skipped with trail note "not configured"; startup `validate()` also fails fast | n/a | yes | startup refusal / 503 |
| All providers fail | `QuotaExhaustedError` w/ full trail | — | yes | **safe 503**; no fabricated content anywhere (verified in 2A `AnalysisError`, 2G `AdvisorError`, 2C warning-only empty extraction) |

Notable: unhandled exception in `GroqProvider.complete` outside HTTPError
(e.g. `json.JSONDecodeError` on a 200 body, or `NameResolution` wrapped
differently) is not caught by `LLMChain`'s `except (RateLimitError,
ProviderUnavailableError)` — a raw transport/parse bug would surface as an
unhandled server error rather than a failover or a clean 503.

## 6. Phase 2A behavior (matches documented intent, minor notes)
Uses the shared chain; temperature 0.2, `json_mode=True`, `max_tokens=4000`.
On unparseable output: adds the offending provider to `exclude`, retries once
(repair prompt), so the SAME logical request can consume up to 6 provider
calls worst case. All-fail → `AnalysisError` → 503 with safe chain
diagnostics (names only). Provider metadata exposed safely (`provider` name on
the analysis; `/api/status` shows chain shape; keys never serialized — tested).
Discrepancy vs docs: none material; ARCHITECTURE.md already states
Cloudflare/OpenRouter are unwired.

## 7. Phase 2G behavior
Same `LLMChain` instance (constructed once in `main.py`, injected). Bounded
history rebuilt per turn; conversation appended **only after a successful
response** (failed calls cannot corrupt history — verified in code and tested).
Malformed output: provider exclusion + one repair attempt, then `AdvisorError`
→ 503. A fallback provider receives the identical messages array (context
injection safe). Gaps: no per-turn token budget; a poisoned repair loop is
bounded to 1 retry; advisor failure preserves history correctly (user message
not recorded — matches design, though the user's question is silently lost on
503 and must be re-sent).

## 8. Configuration (variable names only; no values)
| Var | Purpose |
|---|---|
| `GROQ_API_KEY` | single key shared by all 3 Groq providers; absence fails startup validation |
| `LLM_CHAIN` | ordered `provider:model` entries; default = 3 Groq tiers; non-groq entries fail fast |
| `DISCOVERY_TOKEN_BUDGET`, `SESSION_TTL_SECONDS`, `CORS_ORIGINS` | non-LLM |
No base-URL, per-provider timeout, per-provider key, or model-override
variables exist. Groq timeout is hard-coded at 180 s in `groq.py`.

## 9. Existing test coverage
Deterministic/mocked only (no live tests in suite):
- `tests/test_llm_chain.py` (9): ordering, 429 fall-through, unavailable
  fall-through, unconfigured skip, full-exhaustion trail, key gating, unknown
  provider rejection, secret-free status.
- `tests/fakes.py`: FakeLLM behaviors ok/rate_limited/unavailable/unconfigured.
- Caller-level mocked coverage: `test_profile_analyzer.py` (bad JSON → next
  provider; garbage → AnalysisError), `test_advisor_2g.py` (exhaustion →
  AdvisorError, malformed → provider fallback), `test_verification_claims.py`
  (extraction malformed/empty), `test_api.py` (503 shapes).
- Live: only out-of-suite one-shot validations (Phase 0.5, 2A–2G, live
  fallback). NOT covered anywhere: 401/403 semantics, malformed-200-JSON
  crash path, timeout behavior, retry-storm behavior.

## 10. Resilience gaps (grounded in code)
1. **Shared key/account**: all 3 tiers are one Groq account — a quota
   exhaustion event exhausts the whole "chain" at once; tiers protect against
   per-model limits (e.g. qwen OTPM), not account-level outages.
2. **401/403 retried as transient**: permanent auth failure is attempted on
   all three providers before a 503 (wasted calls, misleading trail).
3. **Uncaught exception class** for malformed-200-JSON inside
   `GroqProvider.complete` bypasses the chain's failover entirely.
4. **No time-based retry/backoff** — 429 → immediate next provider; a burst
   user can burn through all tiers in seconds (observed live during 2G
   validation when 4 questions exhausted the per-minute window).
5. **Repair + exclusion** can double provider calls per logical request
   (bounded, but multiplies token spend under degraded conditions).
6. **Structured-output consistency across providers is untested beyond
   Groq** (no second vendor implemented); qwen's 1K OTPM cap makes it a weak
   third tier for large outputs (documented in Phase 0.5).
7. **180 s hard-coded timeout** — three sequential 180 s timeouts can hold a
   request ~9 minutes worst case.
8. Advisor 503 loses the user's question client-side (must retype).

## 11. Recommended next single step
Status of the intended hierarchy: Groq 3-tier = **ALREADY IMPLEMENTED**;
Cloudflare/OpenRouter = **NOT IMPLEMENTED** (by original design); cross-vendor
resilience = **NEEDS VALIDATION**; 401/403 + malformed-JSON crash + backoff
hardening = **PARTIALLY IMPLEMENTED** (failover exists; error classification
has the two defects above).

Smallest high-value step: **error-classification hardening inside the existing
Groq provider + chain only** — map 401/403 to a non-fallback `AuthError`
(fail fast, clean 503), wrap the 200-body parse in the provider so malformed
JSON becomes ProviderUnavailableError, and classify the uncaught transport
exceptions. No new providers, no schema changes, fully unit-testable with
fakes. Cloudflare/OpenRouter remain a separate future decision requiring
user-created keys.

---

## Addendum 2026-10-08 — failure-classification hardening IMPLEMENTED

The recommended single step is now implemented (no new providers, no backoff,
no timeout change): 401/403 → new `AuthError` → chain **fails fast** (no
pointless retries of the same shared credential across 120b→20b→qwen),
surfacing as the existing safe `QuotaExhaustedError`/503 shape with an
"Authentication/configuration failure" message. HTTP 200 with an unparseable
body is now a recoverable `ProviderUnavailableError` (failover continues);
missing/structurally-invalid fields likewise. Transport failures explicitly
classified: `URLError`, `TimeoutError`, `ConnectionError`,
`http.client.HTTPException`. Programming errors (NameError/AttributeError/
TypeError/AssertionError) are deliberately NOT caught. 429, ordering,
repair policy, and the success path unchanged. 17 new deterministic tests;
299/299 total; healthy-path live check: 120b answered directly, empty trail.

## Addendum 2 — bounded exponential backoff IMPLEMENTED (2026-10-08)

Retryable failures (429/RateLimitError, transport/timeout ProviderUnavailable)
are now retried on the SAME provider with a strictly bounded backoff sequence
(1s, 2s; max delay 4s; exactly ≤2 retries per provider per request, total
wait ≤3s per provider) before the chain falls through to the next provider.
Not retried: AuthError (fails fast per prior hardening), programming errors,
and failures persisting after the bounded retries. Trail entries now include
attempt counts (e.g. "RateLimitError x3 attempts"). Success path, chain order,
repair policy unchanged. 10 new mocked-sleep tests; 309/309 total; healthy
live check still answers directly on gpt-oss-120b with an empty trail.
