# Opportunities for Youth Fallback Investigation — 2026-10-08

Question: can opportunitiesforyouth.org reliably serve as a fallback
opportunity-discovery source for Beyond when Groq Browser Search is
unavailable? Investigation only; no production changes, no Groq quota used.

## A. Accessibility — YES (all evidence from live curl requests, standard UA)
- `/` → HTTP 200, 445 KB HTML; no Cloudflare challenge, no CAPTCHA.
- `/robots.txt` → 200; permissive (only `wp-admin` + one plugin JSON blocked);
  declares sitemap + news-sitemap. WordPress.
- `/sitemap.xml` → 200 → `sitemap_index.xml` with **24 post sitemaps**.
- `/feed/` → 200, valid RSS, 250 KB, ~90 items.
- Category/archive pages and individual posts → all 200 (tested 5 URLs).
- ~12 requests total; zero blocks or timeouts.

## B. Website structure
WordPress site; opportunities are **individual posts** (dated URLs
`/2026/10/08/<slug>/`) organized by categories/tags (scholarships, fellowships,
internships, jobs, grants, competitions, training, conferences — reflected in
titles and category archives). Archive-by-day pages exist and are fetchable.
Simplest reliable retrieval: **RSS feed (latest ~90 items) → post pages**, or
`?s=<query>` search → post pages. Both tested working.

## C. Searchability — GOOD
`/?s=scholarship+computer+science+artificial+intelligence` → 200 with 20
results, several genuinely relevant to the test profile (Apple Hardware PhD
Internships, Ernst Mach fully-funded grant for international students, funded
doctoral programs). Category/tag archives and day archives also work. The site
can meaningfully answer profile-shaped queries — unusual and valuable for an
aggregator.

## D. Extractable fields (tested on 3 real posts: Ernst Mach Grant, AFSEE
Fellowship at LSE, Pfizer Futures Internship)
| Field | Reliability | Evidence |
|---|---|---|
| opportunity name | RELIABLY | post `<title>` + h1 |
| opportunity type | RELIABLY | title/category naming (fellowship/scholarship/internship) |
| publication date | RELIABLY | datePublished meta + dated URL |
| deadline | PARTIALLY | dedicated "Deadline" headings; sometimes honestly absent ("The supplied Pfizer Futures page does not state a general application deadline") |
| funding info | PARTIALLY | "fully funded"/amounts in title + body prose |
| eligibility | PARTIALLY | "Eligible countries"/"Eligibility" sections (prose) |
| organization | PARTIALLY | body prose (e.g. OeAD, LSE, Pfizer) |
| destination/location | PARTIALLY | titles/body ("in Austria", "in the United States") |
| field/discipline, study level | PARTIALLY | titles/body prose |
| application status/open-closed | NOT AVAILABLE (reliably) | not structured |
| opportunity page URL | RELIABLY | canonical URLs |
| official application/source URL | PARTIALLY | external links per post (see E) |

## E. Official-source links — predominantly pattern A/B (aggregator + publisher)
Concrete examples (all fetched live):
- Ernst Mach Grant → `oead.at/en/.../ernst-mach-grant` (the official OeAD page)
  AND `scholarships.at/apps` (official application portal).
- AFSEE Fellowship → `afsee.atlanticfellows.lse.ac.uk/en-gb/apply` (official
  LSE application page).
- Pfizer Futures → `pfizer.com/about/careers` + official program page.
Assessment: the site acts mainly as an **aggregator linking to official
sources**, with its own summary prose. Not every post's official link was
present in the sections sampled, so coverage is high-but-not-universal.
2C verification remains mandatory and authoritative in all cases; OFY is a
DISCOVERY SOURCE, nothing stronger.

## F. Coverage and volume — HIGH
~4,600+ posts (24 sitemaps × ~200 each), 20 results per search page, ~90-item
RSS. Multiple opportunity types (scholarships, fellowships, internships, jobs,
grants, competitions, trainings). Strong geographic diversity with explicit
continent tags; **substantial Africa-focused coverage** (site mission is
youth/African opportunities) — excellent match for Beyond's Phase-0 persona.

## G. Freshness — EXCELLENT
Feed items published **today** (2026-10-08, several per day — roughly 5-10+
posts/day). Archive URLs back to earlier years remain accessible (old posts in
sitemaps). Deadlines are stated per post but publication date ≠ open status —
expired posts remain online; status must be determined by 2C verification, and
the site itself sometimes flags when the official page lacks a deadline.

## H. Technical limitations
- No structured listing data (no per-opportunity JSON-LD); parsing depends on
  heading patterns ("Deadline", "Eligible countries") and prose — robust-ish
  but theme-dependent.
- Heavy pages (~350-450 KB) with affiliate/social clutter; link filtering
  needed to isolate official sources (affiliate links like sjv.io observed).
- WordPress search relevance is keyword-level, not semantic; some duplicate
  results observed in search pages.
- Expired opportunities are not marked as such at the listing level.
- robots.txt is permissive today; any implementation must stay gentle
  (RSS-first access pattern recommended).
- English-only (fine for Beyond v1).

## I. Verdict — RECOMMENDED AS FALLBACK SOURCE
Accessible via plain HTTP, high volume, multi-type, Africa-strong coverage,
same-day freshness, working programmatic search, and — decisively — most
sampled posts link the official source/application portal, fitting Beyond's
discovery→verification architecture exactly. It is a stronger fallback
candidate than LeBoursier (which remains a curated supplement). Residual
risks (prose parsing, affiliate-link filtering, no structured status) are
manageable and squarely downstream-verifyable.

## J. Proposed next step (NOT implemented)
Smallest useful step: an isolated, interface-conforming `DiscoveryProvider`
prototype (not wired into production): fetch RSS → take the N most recent
items (optionally filtered by `?s=` search for profile keywords) → fetch each
post → extract name/type/deadline/eligibility prose + first non-social
external link as `official_url_hint` → emit `OpportunityCandidate`s labeled
`source="curated_source"` (new label, clearly never presented as live search)
with all fields as UNVERIFIED raw context → feed the existing Phase 2C
verification pipeline. Evaluate on ~20 posts before wiring into the
degraded-discovery path.
