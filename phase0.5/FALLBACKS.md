# Fallback Provider Report — Inference & Discovery (2026-10-06)

Statuses: MEASURED (live API test), PUBLIC-API (read from provider's unauthenticated
public endpoint), DOC (official docs, fetched today), 3RD-PARTY (unofficial), UNTESTED.

## A. LLM inference fallback map

**Tier 1 — Groq (MEASURED, validated in Phase 0.5)**
gpt-oss-120b primary; gpt-oss-20b & qwen3.8-27b same-account backups.
200K TPD/model, 8K TPM, clean 429s, no card, no charges possible.

**Tier 2 — Cloudflare Workers AI (DOC; quality UNTESTED — needs user-created key)**
- Card-free Workers Free plan; 10,000 Neurons/day, resets daily UTC; over-limit fails
  with an error (clean stop; paid plan needed for more — so no charges at $0).
- Open-weight catalog: gpt-oss-120b/20b, llama-3.3-70b/3.1-8b, qwen3-30b, gemma-3,
  deepseek-r1-distill (some frontier models like GLM/kimi/deepseek-v4 are paid-only).
- Neuron budget ≈ 10–20K tokens/day of 70B-class generation (DOC-derived estimate)
  → ~1 Beyond session/day equivalent. Adequate as emergency failover, not peer capacity.
- OpenAI-compatible endpoint → same FastAPI client works.

**Tier 3 — OpenRouter :free (PUBLIC-API + DOC; quality UNTESTED — needs key)**
- Card-free signup; free models = 20 RPM / **50 requests/day** without purchased
  credits (1,000/day only after buying ~$10 → violates $0, excluded).
- Live catalog today (public /api/v1/models): 16 :free models incl.
  google/gemma-4-31b-it, nvidia/nemotron-3-ultra-550b (1M ctx), nemotron-3-super-120b.
  Catalog rotates; gpt-oss/Llama not on free today.
- Privacy caveat (DOC): free-model prompts may be used for training → Beyond must
  send only de-identified data or exclude this tier for profile-bearing calls.
- 50 req/day ≈ 2–4 sessions/day of pure inference. Emergency-only.

**Tier 3b — Mistral La Plateforme Experiment (3RD-PARTY + DOC-signup; UNTESTED)**
- Free, no card reported; ~1 RPS, per-workspace limits, lower priority/variable
  latency. Models are Mistral-proprietary (fails "prefer open-weight" as a soft
  constraint). Include only if user accepts proprietary fallback.

**NO-GO:** HF Inference Providers ($0.10/month credits); Cerebras (card required);
GitHub Models (retired); Together (expiring trial credits).

## B. Web discovery fallback map

**Tier 1 — Groq browser search (MEASURED)**: the only validated free dynamic search.
~8–25 queries/day at low effort; rolling-window quota.

**Tier 2 — NONE EXISTS FREE TODAY.** Measured/verified eliminations:
- OpenRouter `:online` web plugin: **costs credits even on free models** ($0.001–0.007+
  per search, DOC) → violates $0. Not a fallback.
- Cloudflare Workers AI: no web-search model in catalog (DOC).
- Brave: card required. Gemini grounding: user-excluded. CSE: dead to new users.
- Keyless (GDELT 429, DDG CAPTCHA, 8 public SearXNG instances 429/403 — all MEASURED).

**Tier 2 (effective) — Degraded-but-honest mode**: registry booster + user-supplied
links + Wikidata/CC-CDX official-domain tracing (all MEASURED working), labeled
"not dynamically discovered".

**Tier 3 (future experiment) — self-hosted SearXNG on Render free**: unlimited if it
works; datacenter-IP blocking risk untested; requires Render account (card-free).

## Recommended chains

- Inference: **Groq (120b→20b→qwen) → Cloudflare Workers AI → OpenRouter :free**
  (de-identified prompts only at the last tier).
- Discovery: **Groq browser search → labeled degraded mode → (later) SearXNG experiment**.
  Do not claim a second free dynamic-search provider; none exists under our constraints.

## To upgrade UNTESTED entries to MEASURED (user actions, all card-free, ~3–5 min each)
1. Cloudflare: dash.cloudflare.com → Workers free plan → API token (Workers AI read).
   Also gives us the account ID needed for the endpoint.
2. OpenRouter: openrouter.ai → GitHub/Google login → create key.
Then re-run phase0.5/model_tests.py with PROVIDER=cf / PROVIDER=or.
