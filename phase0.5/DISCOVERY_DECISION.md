# Discovery Architecture Decision Report (2026-10-06)

Question: can Beyond's requirement — dynamic wider-web discovery, $0, no card, no
paid API, no local software, public web app — actually be satisfied?

## Evidence base (all measured unless noted)

Reference-set coverage across Phase 0 + 0.5 (all discovery via real APIs, all URLs
verified live by direct fetch):

| Reference opportunity | Found by | Official URL verified |
|---|---|---|
| AIMS / AI for Science | Groq browser search (Q1) | ✅ ai.aims.ac.za HTTP 200 |
| Stellenbosch (DeepMind/ML) | Groq browser search (Q1) | ✅ mlai.sun.ac.za HTTP 200 (better than Phase 0's dead 2021 news page) |
| AI4D | Groq browser search (20b probe) | ✅ ai4d.acts-net.org/... HTTP 200 |
| VLIR-UOS ICP Connect | Groq browser search (20b probe, direct query) | ✅ vliruos.be/get-funded/... HTTP 200, correct 29-country eligibility |
| Data Science Africa | Phase 0 stand-in + official URL in results | ✅ datascienceafrica.org HTTP 200 (Phase 0) |

Long-tail: climate/geospatial obscure query returned a real consortium scholarship
(Makerere 2026 announcement live, HTTP 200; official CREATE-GreenAfrica site HTTP 500
— correctly a "verified via secondary, official unreachable" case). Honesty behaviors
observed: UNVERIFIED labels for unstated funding; stale-info flagging. One honest
recall miss: generic query returned AIMS Co-op instead of VLIR-UOS (query design matters).

## Option-by-option verdicts

### 1. Groq built-in browser search (Exa) — CONDITIONAL GO (the only viable backbone)
- Coverage/quality: demonstrated above; freshness excellent (2026 pages); returns
  official URLs (6/6 verified live across experiments).
- Query cost measured: 11.5K–125K tokens/call. Controllable: "keep browsing brief"
  + reasoning_effort=low → 11.5K–38K (best measured runs). Worst-case runaway browsing.
- Capacity: 200K tokens/day per model (rolling 24h window — measured, NOT calendar
  reset), gpt-oss-120b + gpt-oss-20b both search-capable → ~400K/day →
  **~8–25 queries/day realistic**, i.e. **1–2 full discovery runs/day** (6–8 queries each).
- Runs server-side on Groq → our Render datacenter IP is irrelevant; production-safe.
- Card: none. Charges: impossible (no billing instrument). Exhaustion: clean 429.

### 2. Keyless/public free search — NO-GO as backbone (all measured)
- GDELT: 429-blocked. DuckDuckGo html: CAPTCHA. Public SearXNG instances: JSON API
  disabled or instant 429/403 (tested 8 instances today). Mojeek: paid only.
- Keep as supplements: Wikidata org→domain tracing (works), CC/IA CDX (URL lookup),
  robots/sitemap (page location on known domain).

### 3. Self-hosted SearXNG on Render free — UNVALIDATED HYPOTHESIS, high risk
- Requires a Render deploy to test (account creation = user action, card-free).
- Known risk pattern: upstream engines (Google/Bing/DDG) actively block datacenter
  IPs — same class of failure as GDELT/DDG here. ToS-gray, maintenance burden.
- Would give unlimited query volume IF it works. Cannot be recommended on evidence;
  could be tested later as capacity expansion, not as the foundation.

### 4. Everything else — excluded by constraints
- Brave: card required. Gemini grounding: excluded by user decision. CSE: closed to
  new users (dead Jan 2027). OpenRouter: not a search provider.

## The honest statement of what $0 buys

Dynamic discovery **is achievable** at $0, but **rationed**: ~1–2 full discovery
runs per day, not on-demand discovery for every user session. Inference capacity
(~40–60 sessions/day) is not the constraint; discovery is. A public Beyond at $0
must therefore be honest in UX: sessions beyond the daily discovery budget run in
degraded mode (registry booster + user-supplied links + labeled "not dynamically
discovered today"). This does NOT weaken the discovery requirement — dynamic
discovery remains the core, delivered within a measured daily budget.

## Recommendation

CONDITIONAL GO on a hybrid discovery layer, in priority order:
1. **Groq browser search** as the dynamic backbone (budgeted queue, low reasoning
   effort, brief-browsing prompt, rolling-window quota tracker).
2. **Verification pipeline** unchanged (fetch → quote-backed claims → verified/unverified).
3. **Registry booster + user links** for overflow sessions, explicitly labeled.
4. Optional later experiment: self-hosted SearXNG on Render as volume expansion.
Provider isolation (thin search-provider interface) so any future search provider
(CSE-successor, SearXNG, Brave-if-policy-changes) drops in without rewrites.
