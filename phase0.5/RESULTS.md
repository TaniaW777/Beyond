# Phase 0.5 — Remote Inference & Groq Validation Results (2026-10-05)

All numbers below are **measured** unless labeled otherwise. API key kept in
Windows user env only; never printed/written/committed. Raw JSON evidence in
this directory (`model_tests_*.json`, `retry_de_*.json`, `browser_search_results_*.json`,
`bs_probe_*.json`).

## Model quality (Tests A–E, executed)

| Test | gpt-oss-120b | gpt-oss-20b | qwen3.8-27b |
|---|---|---|---|
| A profile analysis | PASS — ~10 structured sections, flags missing data | PASS | PASS |
| B ranking strict JSON | PASS, valid JSON, 5 entries, sensible fits (75–95) | PASS (ranked VLIR-UOS #1, defensible) | PASS (fit 95 AIMS) |
| C action plan | PASS 3.6s | PASS on retry (429 first) | PASS on retry; single-call max_tokens 3000 > 1000 OTPM rejected once |
| D context recall | PASS — recalled "full funding" constraint unprompted | PASS recall; one run returned empty content (200) | PASS; correctly refused to invent programs |
| E JSON 5-run | **5/5 valid** | **5/5 valid** | **5/5 valid** (0/5 first pass = all 429s, not parse failures) |

Latency (non-search): 0.6–6.7s/call. Zero refusals, zero truncation except one
empty-content 200 on 20b (D1 retry).

## Token consumption (measured totals)

- Full A–E suite (11–14 calls): **~8.5K tokens (120b), ~11.5K (20b), ~12K (qwen)**
  → a full Beyond session's *inference* ≈ **10–15K tokens** (v1 ~8 calls: profile,
  report, plan, 3–5 chat turns). Old 25–40-call assumption unnecessary.
- Browser-search calls: **55K–125K tokens EACH** (search results injected into prompt;
  measured 124,970 / 117,860 / 84,905 / 55,714 / ~85K). Cached tokens partially offset.

## Rate limits observed in practice (measured via 429 error bodies)

- Per model: 30 RPM / **8K tokens-per-minute** / **200K tokens-per-day** (matches docs).
- qwen3.8-27b additionally: **1,000 output-tokens-per-minute**; requests whose
  expected output exceeds it are rejected outright (not just throttled).
- 429s stop cleanly with informative error + retry window; no charges possible (no
  billing instrument). Rate-limit response arrived in <1s.
- One Cloudflare 1010 UA-block on default python User-Agent (fixed with standard UA).

## Browser-search discovery experiment (executed, 4/7 queries — rest hit TPD)

- Q1 (AI Master's scholarships Africa): PASS — returned table with official URLs incl.
  **ai.aims.ac.za** and **mlai.sun.ac.za** (a current-looking Stellenbosch ML page —
  new find vs Phase 0's dead 2021 news page).
- Q4 (summer school ML Africa): PASS — structured table with URLs, funding marked
  UNVERIFIED where not stated (correct honesty behavior).
- Q-AI4D (Phase 0's miss, on 20b): **FOUND** — ai4d.acts-net.org scholarship page with
  funding ($27K), eligibility; URL verified live (HTTP 200, 1.2s).
- Q-obscure (climate/geospatial long-tail, on 20b): returned obscure programs
  (e.g. "CREATE-GreenAfrica" consortium mobility scholarship) — **not yet verified;
  could be hallucinated; needs downstream fetch before counting**.
- URLs returned were verified live: 3/3 HTTP 200 (1.0–1.9s).
- Discovery recall vs reference set: 4/4 queried targets surfaced incl. the Phase 0
  miss (AI4D). VLIR-UOS/DSA queries blocked by TPD — untested today.

## Capacity at $0 (inferred from measured tokens + documented quotas)

- Inference: 200K TPD per model, 3 models → **~40–60 full sessions/day** by tokens;
  practical limit is 30 RPM / 8K TPM pacing (fine for 1–3 concurrent users).
- Discovery via Groq browser search: 200K TPD budget consumed at 55–125K/query →
  **~2–3 discovery queries/day per model** ⇒ ~1 discovery run/day. THIS is the
  binding constraint, not inference.
