# Discovery-Fallback Investigation: LeBoursier (leboursier.net) — 2026-10-08

Question: can LeBoursier act as a fallback opportunity-discovery source when
Groq Browser Search is unavailable? Investigation only; no production changes.

## A. Accessibility — YES
- Publicly accessible; plain HTTP fetches with a standard User-Agent worked on
  every attempt (no Cloudflare/CAPTCHA observed). Evidence (curl, -A Mozilla):
  - `/` → 200, 283 KB HTML
  - `/robots.txt` → 200 (WordPress; only `Disallow: /wp-admin/`; sitemap declared)
  - `/sitemap_index.xml` → 200 (post/page/category/alumni/local sitemaps)
  - `/feed/` → 200, valid RSS (15 KB)
  - `/bourses/` → 200 (332 KB); `/bourses-octobre/` → 200 (280 KB)
  - ~8 requests total, zero blocks/timeouts.

## B. Retrieval method — simplest working: direct HTTP
1. Direct HTTP retrieval works everywhere tested. 2. Site search (`/?s=...`)
   works (200) but returned only 4 loosely-related articles for our English
   CS/AI query. 3. Sitemap: post-sitemap has only 44 posts (guide-style pages).
   4. RSS feed: valid, recent, low volume (~10 items). Best method: fetch the
   periodic roundup listing pages (e.g. `/bourses-<month>/`) discovered via the
   RSS feed / sitemap, then parse entries.

## C. Searchability — PARTIAL
- No query-oriented search for profiles. Content is curated roundups
  ("Bourses d'études disponibles en octobre 2026") and per-scholarship guides.
  Relevance to our test profile (CS student, AI/ML): the October 2026 roundup
  includes genuinely relevant entries (ENS Paris international selection,
  IP Paris PhD Track, Erasmus Mundus masters, Maastricht U, Twente U) alongside
  math/other fields. The site targets Francophone (mostly African) students —
  matching our Phase-0 test persona well, but coverage is curated, not
  query-driven.

## D. Extractable information (verified on /bourses-octobre/)
- name: YES (e.g. "University of Twente Scholarship", "Bourse Sophie Germain",
  "USTC Fellowship", "CAS-ANSO")
- destination: YES ("Pays-Bas", "France", "Chine")
- study level: YES ("master", "master et doctorat", "parcours master-doctorat")
- deadline/cycle: YES with honest uncertainty language — e.g. "15 octobre 2026",
  "1er avril 2027", "Dates de la prochaine campagne à publier", "Calendrier 2027
  non confirmé" (matches Beyond's no-inference convention)
- field/discipline: PARTIAL (prose, e.g. "M1 et M2 de mathématiques")
- organization: PARTIAL (prose, e.g. "Fondation Mathématique Jacques Hadamard")
- eligibility/funding: PROSE ONLY (in guide paragraphs, not structured)
- publication date: YES (WordPress post dates)
- opportunity page URL: YES (LeBoursier URLs)
- official/source URL: PARTIAL — some entries carry official links
  (edinburgh-global.ed.ac.uk, english.ucas.ac.cn, erasmus-plus.ec.europa.eu,
  campusfrance.org); others have none in the listing itself.
- Listing pages are NOT structurally marked up (1 generic JSON-LD block, 1
  table; entries are inline-formatted prose "Name Pays · niveau dates"), so
  parsing depends on a consistent "·"-separator pattern — moderately fragile.

## E. Official-source availability — PARTIAL (pattern B/C mix)
LeBoursier links to original official sources for some entries (B) and
summarizes others without a source link (C). Consistent with Beyond's
architecture: LeBoursier must be a DISCOVERY SOURCE only; every deadline,
funding and eligibility claim must flow through Phase 2C verification against
the official page. LeBoursier's own honest "to be published / not confirmed"
wording is a good fit but must not be propagated as verified fact.

## F. Technical limitations
- Low volume: 44 posts + ~monthly roundups; not a high-throughput source.
- French-only content (fine for our Phase-0 persona; limits generality).
- No structured data for listings; regex/HTML parsing of prose entries is
  brittle to theme changes.
- Per-entry official links are inconsistent; some roundups link only sections.
- Site search is weak for English/profile-style queries.
- Unverified uptime/longevity (personal/mission-driven site, GoFundMe link).
- robots.txt permissive today; any crawler must respect it and stay gentle.

## G. Recommendation — POSSIBLE BUT NEEDS MORE WORK
Accessible and epistemically well-aligned (honest cycle language, partial
official links), but as a *fallback discovery source* it needs dedicated
parsing of roundup pages, French-field mapping, and handling for missing
official links. Volume is low. It could be a useful *supplement* for
Francophone-African audiences rather than a general fallback backbone.

## H. Next step (NOT implemented)
Smallest useful step: an isolated, interface-conforming `DiscoveryProvider`
prototype (outside the production wiring) that consumes the RSS feed to find
the latest roundup URL, parses its entries into `OpportunityCandidate`
(source="registry_booster"-style labeling, e.g. a new `curated_source` label),
extracts name/destination/level/dates as UNVERIFIED raw context, and passes
every candidate through the existing 2C verification pipeline. Evaluate on
2–3 roundups before deciding to wire it into the degraded-discovery path.
