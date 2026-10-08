# Opportunities for Youth — Prototype Evaluation — 2026-10-08

Isolated prototype (`phase_fallback/opportunities_for_youth/`), NOT integrated
into production. Direct HTTP only; no LLM, no Groq quota, no persistence.

## Objective
Determine whether real OFY posts can be converted into UNVERIFIED candidate
records compatible with the Phase 2C verification pipeline, and measure
extraction quality.

## Retrieval method
RSS feed (`/feed/`, 10 unique dated post URLs in practice) topped up by the
site's WordPress search (`/?s=scholarship+fellowship`, 33 URLs) → URL
deduplication (9 dupes skipped) → fetch up to 20 posts (0.8 s delay, 25 s
timeout, 750 KB cap). All statuses handled; transport failures skip without
crashing; HTTP-error posts become note-carrying records.

## Extraction method
Scoped to `<article>`/entry-content (avoids sidebar widgets — an initial false
100% funding rate from a sidebar heading was caught and fixed during live
testing). Title from og:title with site-suffix stripping; deadline/eligibility/
funding captured verbatim after matching headings; type from controlled title
keywords; destination from a naive "in <Place>" title heuristic; external links
filtered (social/share/affiliate/tracking) with tracking params stripped,
keeping up to 5 candidates — first is `official_url_hint` (HINT only).

## Fields tested (live, 20 posts)
| Field | Rate | Assessment |
|---|---|---|
| retrieval success | 1.00 (20/20, 0 errors) | reliable |
| title | 1.00 | reliable |
| official_url_hint | 1.00 | reliable, hint-quality |
| deadline (verbatim) | 0.65 | good; absent headings honestly missing |
| opportunity type | 0.70 | keyword-based; misses e.g. "Programme" |
| funding (verbatim) | 0.55 | heading-dependent |
| eligibility (verbatim) | 0.25 | heading-dependent |
| destination | 0.15 | naive heuristic, partial matches |
| organization | 0.00 | not implemented (would need body mining) |
| duplicate rate | 0.21 across sources | handled by URL dedup |

## Examples — successful
- Atlantic Fellows 2027–28 (fellowship): deadline verbatim + official hint
  `afsee.atlanticfellows.lse.ac.uk/en-gb/apply`.
- UN Human Rights Officer jobs: deadline verbatim + hint `careers.un.org/...`.
- WISE EdTech Accelerator: deadline "October 31, 2026" + funding text + hint.

## Examples — incomplete
- Pfizer Futures internship: no deadline heading (correctly not invented);
  hint `pfizer.com/about/careers`.
- MENA Regenerative Agriculture "Programme": type not recognized; no deadline
  heading; hint retained (tracking params stripped).

## Problematic cases
- First live pass produced a FALSE 100% funding rate (sidebar "Funding…"
  widget) — fixed by article-scoping; an object lesson for 2C grounding.
- Some hints point to secondary coverage (edugist.org) rather than the program
  itself — expected; hints are explicitly not verified official URLs.

## Official URL hint quality
High detection rate; mixed authority (true official portals like lse.ac.uk,
careers.un.org, pfizer.com alongside secondary coverage). Correct usage: pass
all candidates to 2C for source classification; the hint must never be
promoted to "official" by discovery.

## Limitations
Prose/heading parsing is theme-dependent; organization not extracted;
destination weak; eligibility sparse; everything French-free but
English-only; expired posts not marked (2C's job); ~0.8 s/post crawl pace.

## Recommendation — READY FOR INTEGRATION
Retrieval is fully reliable (20/20, 0 errors), titles/deadlines/hints extract
at useful rates, uncertainty is preserved honestly (no invented fields), and
records convert losslessly into the existing `OpportunityCandidate` schema
(`source="curated_source"`, everything UNVERIFIED). Remaining gaps
(organization, destination, eligibility) degrade richness, not correctness —
2C verification is unaffected. Recommend wiring as the degraded-mode fallback
behind the existing `DiscoveryProvider` interface with the `curated_source`
label, pending explicit instruction.

## Prototype tests
11 deterministic fixture tests (no network): normal post, missing
deadline/funding/eligibility/external link, multiple links, social/affiliate
filtering, malformed HTML, HTTP failure, feed/search dedup, lossless labeled
candidate conversion. Full backend suite: 271/271 passing (unaffected).
