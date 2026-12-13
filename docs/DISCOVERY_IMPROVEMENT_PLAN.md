# Beyond — Discovery Improvement Plan (DQ)

Status: **planned, awaiting the user's approval** (2026-11-08). Nothing in this document is implemented yet. Decided so far: Q4 (exclude wrong-type opportunities, 2026-11-08).
Task statuses live in `docs/EXECUTION_PLAN.md` (section "Discovery quality"); execution evidence goes to `docs/EXECUTION_LOG.md`.

Source: the read-only discovery audit of 2026-11-08 (findings D1–D9, hypotheses H1–H2), re-checked against the code on the same day, and the approved specification (revision 118: §3, §4.2, §7, §8.2).

## 1. Constraints this plan keeps

- **Interface frozen.** No screen, field, control, layout, style or copy change. New information reaches the user only through data the screens already render: `priority_label`, `rationale`, `risks`, `unknowns`, `strategy.*`, `funding.statement`, the discovery `status` note and `unchecked_without_url`.
- **Discovery statuses unchanged.** The §7.6 status set stays as is, so the frontend's fixed messages keep working without copy changes.
- **API changes are additive only.** No field is removed or renamed; contract fixtures are regenerated (`BEYOND_WRITE_FIXTURES=1`) and checked by `contract.test.ts`.
- **S1/S2 untouched.** The seven protected files stay byte-identical (`ofy.py` included: the fallback query is built in `main.py`). The S2 limits, slots, search budget and single-worker rule are unchanged. The 4-query cap per run (§8.2) and the 5-candidate verification cap (§3, §7.3) stay.
- **No new dependency, no new model, no extra LLM call per run.** Objectives are extracted by the existing profile-analysis call.
- **No local opportunity cache**, no `registry_booster`, no user-link ingestion (each would be a separate decision).
- **No Groq in automated tests.** Fakes only; one manual real-provider run at the end, by the user (it uses quota).

## 2. Findings re-checked (2026-11-08)

| ID | Finding | Status in the code today | Evidence |
|---|---|---|---|
| D1 | Queries ignore the immediate priority when a field exists; templates are scholarship/degree oriented; the fallback query hard-codes "scholarship fellowship" | **Still present.** Partly mitigated by B1: `primary_goal` carries the priority, but `QueryGenerator` uses it only when no field is known | `discovery/queries.py:15-30, 43-90`; `main.py:300-302` |
| D2 | Literal `None` in gap queries when the degree is unknown | **Still present** | `queries.py:71` (the audit cited 80-81 by mistake) |
| D3 | Introductions and table headers become candidates; names include URLs and other columns; citation-style answers lose links | **Still present** (reproduced offline) | `groq_search.py:63-81` |
| D4 | Every non-200 HTTP error is raised as a quota error and stops the run | **Still present** | `groq_search.py:108-111`; `discovery/base.py:212-224` |
| D5 | Per-query outcomes and `fallback_used` aren't kept | **Still present.** The session stores `{"status"}` only; the frontend resets `fallback_used` to false on restore. Partly mitigated: the status and `unchecked_without_url` survive | `main.py:349`; `frontend/src/session/state.ts:329` |
| D6 | No opportunity-type check in selection, verification, matching or reporting | **Still present.** The analyzer prompt (§4.2 rule) mentions "the opportunity type", but no schema field exists for it | `selection.py`; `matching/matcher.py`; `schemas.py:248-258` |
| D7 | No minimum fit: every match becomes a report entry and the only one is rank 1; labels like "high-priority" don't consider fit | **Still present** | `reporting/generator.py:121-132, 197-221`; `matching/ranking.py:48-62` |
| D8 | The advisor context has no discovery status, failures, unchecked count or origin | **Still present.** Partly mitigated for the user (Screen 05 shows the partial note and the unchecked count), not for the advisor | `advisor/context.py:91-110` |
| D9 | `docs/ARCHITECTURE.md:36` says no fallback exists; `registry_booster` has no producer; `UserLinksSource.add_link` is never called | **Still present** | as stated |

Not a defect: there is no local opportunity cache; OFY is a live, labelled fallback (`curated_source`).

### Unverified (instrumentation needed, not assumed)

| ID | Question | How it will be settled |
|---|---|---|
| H1 | Did a Groq 429 stop the latest run early? | DQ3 per-query logging (HTTP status, error category, Retry-After), then the DQ9 real run |
| H2 | Did run 1 select nothing because no candidate had a URL? | DQ3/DQ6 per-query candidate counts and `unchecked_without_url`, recorded in the session and logs |
| U1 | What exactly does a Groq `browser_search` response contain (citations, tool metadata with URLs)? | One real response captured in DQ9 (structure only, redacted) — needs approval (decision Q8). Until then DQ4 relies on the answer text |
| U2 | Does `gpt-oss-120b` with `browser_search` follow a "JSON array in the answer" instruction reliably? | DQ4 parses JSON when present and falls back to the text parser; measured in DQ9 |
| U3 | Does the profile LLM extract objectives reliably from free text? | DQ1 validation rules + fakes; measured on real profiles in DQ9 |
| U4 | Token cost per query after the prompt change | DQ3 logs tokens per query; compared in DQ9 |

## 3. Design

### 3.1 Objectives (Workstream A)

New structured field, filled by the existing profile-analysis call:

```
SearchSignals.objectives: list[Objective]          # at most 6 extracted, deduplicated
Objective {
  id: "o1".."o6"                                   # assigned server-side
  type: internship | job | part_time_job | scholarship | fellowship |
        degree_program | research_position | training | competition | other
  field: str | null                                # e.g. "digital marketing"
  level: str | null                                # e.g. "master's", "entry-level"
  compensation: paid | unpaid | any | unknown      # meaningful for internship/job types
  schedule: full_time | part_time | unknown
  geography: str | null                            # only when stated
  horizon: now | later                             # "later" = career aspiration, not searched
  quote: str                                       # the user's words that state it
  source_fields: [immediate_priority | career_goals | personal_story | primary_field]
}
```

- **Extraction:** `_SCHEMA_DESCRIPTION` and two new prompt rules in `profile_analyzer.py`: list every distinct opportunity the user is seeking now, from all four fields; never collapse different types; long-term aspirations get `horizon: later`; ambiguity goes to `profile_uncertainties`, never to an invented objective.
- **Server-side validation** (new `analysis/objectives.py`, deterministic, no LLM):
  - drop an objective whose `quote` isn't found in the submitted text (after the existing `normalize_text`), so the model can't invent one;
  - coerce unknown enum values to `other`/`unknown`;
  - consolidate duplicates by `(type, level, compensation, schedule, field)`, keeping all quotes and source fields;
  - assign ids in order of first appearance in the input text (a stable order, not a priority).
- **Keyword fallback** (same module): when the model returns no valid objective, a conservative keyword pass over the priority and goals (internship, job, part-time, scholarship/funding, master's/PhD, fellowship) creates objectives with the matched phrase as `quote`. If nothing matches, behavior is today's (field/degree templates).
- `SearchIntent.objectives` carries the searchable ones (`horizon == now`).

### 3.2 Queries (Workstream B)

- One template family per objective type, rendered by a single function that omits empty parts and rejects any query containing `none`, `null`, empty placeholders or doubled spaces. Example families:
  - internship: `"{compensation} {field} internships for {level} students {geography}"`, `"{field} internship programs {geography} {current year}"`
  - job: `"entry-level {field} jobs {geography}"`, `"junior {field} roles for recent graduates"`
  - part_time_job: `"part-time {field} jobs for students {geography}"`
  - scholarship: today's funding/broad/lesser-known/institutional templates, restricted to this type
  - fellowship, degree_program, research_position, training, competition: one or two templates each
- **Budget (unchanged cap of 4 per run):** round-robin over searchable objectives in id order, one query each first, then a second variant while the cap allows. With more than 4 objectives, the extra ones aren't searched in this run and are recorded as `not_searched` (shown to the advisor; see Q2).
- Themes become `"{objective_id}:{type}:{variant}"` so `found_in_queries` records which objective found each candidate.
- Deduplication by normalized query text (exists today) plus by `(type, field, level)`.
- Fallback query (OFY) is built per run from the first searchable objective's type keyword and field, e.g. `"digital marketing internship"`; `ofy.py` itself is not changed.
- Profiles with no objectives keep today's templates and order (backward compatible).

### 3.3 Provider errors (Workstream C)

`groq_search.py` raises distinct errors; `discover_run` decides per category:

| Category | Source | Effect on this query | Effect on the run |
|---|---|---|---|
| `rate_limited` | HTTP 429 | Retry once after `Retry-After` if ≤ 10 s and the run's total extra wait stays ≤ 20 s (outside the search slot) | If still limited: remaining queries are marked `skipped_rate_limited`; status `partial` if anything succeeded, else today's `budget_exhausted` handling (the S2 decision of 2026-11-08 is kept) |
| `auth` | HTTP 401/403 | failed | Stop: every query would fail. Status `provider_unavailable` (fallback runs, as today) |
| `bad_request` | HTTP 400/404/413/422 | failed, no retry | Continue with the next query |
| `server_error` | HTTP 5xx | one retry after 2 s | Continue |
| `timeout` | socket timeout | failed, no retry (a timeout already cost up to 240 s) | Continue |
| `network` | other `URLError` / connection errors | failed | Continue |
| `slot_busy` | `SearchSlotBusyError` (S2) | unchanged | unchanged |
| `shared_budget` | `SharedSearchBudgetExhaustedError` (S2) | unchanged | unchanged |

- `QueryRun` gains `objective_id`, `error_category`, `http_status`, `retry_after_s`, `attempts`, `duration_ms`, `tokens`.
- One log line per query at INFO: generation, theme, category, HTTP status, candidate count, tokens, duration. **No query text, no session ID, no key.**
- A run counts as complete only when every planned query ran with `ok` or `no_results`.

### 3.4 Candidate extraction (Workstream D)

- The search prompt names the objective type it is looking for and asks for a fenced JSON array: `name, organization, url, opportunity_type, location, deadline_text, compensation_text, evidence`.
- Parser order: (1) JSON array if present and valid; (2) improved text parser:
  - markdown tables parsed by header names, the header and separator rows skipped;
  - `[name](url)` links split into name and URL;
  - URLs removed from names; names trimmed of list markers and separators;
  - blocks without a list marker and without a URL (introductions, closing remarks) skipped;
  - citation markers (`【n†…】`) kept as "no URL" (honest: counted in `unchecked_without_url`) unless U1 shows the response carries the URLs.
- `OpportunityCandidate` gains optional, **unverified** fields: `opportunity_type`, `objective_ids`, `location_text`, `deadline_text`, `compensation_text`. Verification stays the only authority.
- `dedupe.py` merges the new fields (union of `objective_ids`; first non-empty text field kept).

### 3.5 Selection, verification, matching and fit (Workstream E)

- **Selection (changes §7.3 — needs approval, Q1):**
  - per-objective fairness: the 5 places are given round-robin to objectives that have candidates with URLs, each objective's list sorted by today's §7.3 key;
  - `relevance_hits` also counts the objective's type word and field;
  - a candidate whose stated type is **wrong-type** (definition below) is not selected for verification; it stays in the session's `candidates` with `excluded_reason: "wrong_type"` and is counted in `excluded_wrong_type`;
  - candidates without a URL, the host-variety rule and the cap of 5 are unchanged.
- **Verification:** `EvidenceExtractor` also extracts two claim categories, `opportunity_type` and `compensation` (paid/unpaid/stipend), with the same evidence rules as today. Missing stays unknown.
- **Matching:** new dimensions:
  - `objective_alignment`: supported if the verified type matches a searched objective, contradicted if it matches none, unknown otherwise;
  - `compensation`: only for internship/job objectives with a stated paid/unpaid preference.

  Dimension applicability per type: funding coverage applies to scholarship/fellowship/degree; it is `not_applicable` for job/internship.
- **Wrong-type exclusion (Q4, decided 2026-11-08: EXCLUDE).** Wrong-type opportunities never appear as recommendations anywhere the user sees them.
  - **Definition.** An opportunity is wrong-type when its type is established and matches none of the run's searched objectives.
    - Its type comes from the verified `opportunity_type` claim when there is one, otherwise from the type stated in discovery.
    - Matching uses one compatibility table in code, tested on its own:
      - scholarship ↔ fellowship (funding);
      - internship ↔ research_position;
      - job ↔ part_time_job, where schedule differences are a fit question, not a type question;
      - every type matches itself.
  - **Not wrong-type:**
    - a type that isn't established (alignment `unknown`);
    - a run whose objectives include `other`;
    - a profile with no objectives (today's behavior).
  - **Not the same as low fit.** A correct-type opportunity with weak evidence or low scores is handled by the fit rules below (Q5), not by this exclusion.
  - **Where exclusion applies:**
    - not selected for verification;
    - if verification establishes a wrong type, left out of report entries, the action plan and the advisor's list of opportunities;
    - ranking runs only on the remaining matches.
  - **Kept internally for diagnostics only:**
    - the candidate and its `verified` record stay in session memory with `excluded_reason: "wrong_type"`;
    - `discovery` holds the `excluded_wrong_type` count per objective;
    - the server logs the count (no names, no URLs);
    - the advisor context receives only the count, never the names, and a rule says excluded items are not recommendations.
  - **No UI change.** Excluded items simply aren't in the data the screens render. No new section, label, message or count is shown.
  - **When exclusion leaves zero report entries:** today the pipeline treats a report without entries as an unsuccessful run (R1 rule: "an incomplete report is not a successful analysis"). A first run would then show "Your analysis didn't finish", and a rerun would restore the earlier results. Whether that is the right outcome when the search worked but found only wrong-type results is decision **Q13**. DQ5 must also check which existing screen state a zero-entry report shows. If no existing honest state fits, it stops and asks; it never adds UI.
- **Fit and labels (D7, Q5)** apply only to opportunities that passed the type check: an entry is a *strong target* only when alignment isn't contradicted, eligibility isn't `ineligible`, at least one dimension is supported, `compatibility_score ≥ 50` and `confidence_score ≥ 40` (defaults, Q5). The confidence floor matters because `compatibility_score` is computed over known dimensions only (`schemas.py:535`): one supported dimension with everything else unknown can score 100. Otherwise its `priority_label` says "weak match — not a recommended target". Weak entries of the correct type rank after strong ones. Report visibility and actionability are separate decisions: weak and moderate entries of the correct type may stay in the report entries (the `filter_below_threshold` API flag is opt-in, not the default, so below-threshold entries are normally retained with a weak/moderate label); they are not excluded wholesale. Only strong targets may generate application-preparation actions, drafting steps, application metrics or current-cycle priorities in the action plan; strong expired targets get future-cycle monitoring/preparation instead. Weak and moderate entries still receive verification/remediation actions for unknown or contradicted dimensions. When there are no strong targets, the plan offers no application steps for those entries and falls back to the reusable-materials/monitoring message.

### 3.6 Provenance (Workstream F)

- `session.data["discovery"]` keeps:
  - the run state: `status`, `provider`, `fallback_used`, `fallback_provider`, `degraded_reason`, `shared_budget_exhausted`, `slot_busy`, `complete`;
  - the searches: `objectives` (searched and not searched) and `query_runs` (without query text in logs; with it in session memory only);
  - the counts: `n_candidates`, `unchecked_without_url`, and per-objective `found` / `selected` / `excluded_wrong_type` counts (diagnostics; never displayed by the frozen UI).
- `GET /api/session/{id}` returns these additively; `frontend/src/session/state.ts` restores `fallback_used` from the summary instead of `false` (logic only, no visual change).
- R1 snapshots already include `discovery` (`sessions.py` `RESULT_KEYS`), so it survives reruns and restore.
- Report entries gain `origin` (live_search / curated_source) and `objective_ids` (additive).

### 3.7 Report and advisor (Workstream G)

- `advisor/context.py` adds a `discovery_2b` block:
  - status and `complete`;
  - objectives searched and not searched;
  - per-objective found/selected/verified/unchecked counts;
  - failed queries by category;
  - `fallback_used`, and each entry's origin and alignment;
  - the `excluded_wrong_type` count only, never the excluded names or links.
- `advisor/chat.py` gets two rules:
  - excluded wrong-type results are not opportunities to recommend; the advisor may say that some results didn't match the type of opportunity asked for and were left out, without naming them;
  - when `complete` is false, never say the listed opportunities are the only ones; say the search was incomplete and why; name objectives with no strong target.
- The report overview gains limitations for partial discovery and fallback use (data only).

### 3.8 Fallback (Workstream H)

- Trigger unchanged: only when live search is unavailable (`provider_unavailable`, `budget_exhausted`, `degraded`, `search_busy`). No per-objective fallback in this round (Q9): curated leads inside a `partial` run would need a UI label the frontend doesn't have.
- Fallback query becomes type-aware (3.2). `curated_source` origin is carried into report entries and advisor context (3.6, 3.7).

## 4. Phases

Each phase ends with its tests, the backend suite from `backend/`, the frontend checks when the frontend or a contract changes, the S1 hash check and a log entry. Three repair attempts at most per failure.

| Phase | Scope | Files expected to change | Depends on |
|---|---|---|---|
| DQ1 | Objectives (3.1) | `backend/app/schemas.py`, `backend/app/analysis/profile_analyzer.py`, new `backend/app/analysis/objectives.py`, `backend/app/main.py` (`submit_profile` post-processing), new `backend/tests/test_objectives.py`, `backend/tests/test_profile_analyzer.py` (prompt assertions), `backend/tests/test_contract_fixtures.py` + regenerated `frontend/src/test/fixtures/api/*.json`, `frontend/src/api/types.ts` | — |
| DQ2 | Objective-aware queries (3.2) | `backend/app/discovery/queries.py`, `backend/app/main.py` (`_discover_leased`), new `backend/tests/test_queries_objectives.py`, `backend/tests/test_discovery_2b.py` (only where template expectations change, each change logged) | DQ1 |
| DQ3 | Error classification, bounded retry, instrumentation (3.3) | `backend/app/discovery/groq_search.py`, `backend/app/discovery/base.py`, new `backend/tests/test_discovery_errors.py` | DQ2 (themes) |
| DQ4 | Extraction and dedupe (3.4) | `backend/app/discovery/groq_search.py` (prompt) and new `backend/app/discovery/parse.py`, `backend/app/discovery/dedupe.py`, `backend/app/schemas.py` (candidate fields), new `backend/tests/test_candidate_parse.py` + `backend/tests/fixtures/discovery/*.txt` | DQ2 |
| DQ5 | Selection, verification categories, matching, wrong-type exclusion (Q4), fit labels, plan (3.5) | `backend/app/discovery/selection.py`, `backend/app/verification/extract.py`, `backend/app/verification/claims.py`, `backend/app/schemas.py` (claim categories), `backend/app/matching/matcher.py`, `scoring.py`, `ranking.py`, `backend/app/reporting/generator.py`, `backend/app/planning/generator.py`; tests: new `test_objective_matching.py`, `test_fit_threshold.py`; `test_selection.py`, `test_reporting_2e.py`, `test_planning_2f.py` (only where approved behavior changes) | DQ1, DQ4 |
| DQ6 | Provenance persistence (3.6) | `backend/app/main.py` (`_discover_commit`, `session_summary`), `backend/app/reporting/generator.py` (entry origin), `frontend/src/api/types.ts`, `frontend/src/session/state.ts`, contract fixtures; new `backend/tests/test_discovery_provenance.py`; `frontend/src/session/state.test.ts` | DQ3, DQ4 |
| DQ7 | Advisor context and report limitations (3.7) | `backend/app/advisor/context.py`, `backend/app/advisor/chat.py`, `backend/app/main.py` (context call), `backend/app/reporting/generator.py`; `backend/tests/test_advisor_2g.py` + new `test_advisor_discovery_context.py` | DQ6 |
| DQ8 | Fallback query and documentation (3.8, D9) | `backend/app/main.py` (fallback query), `docs/ARCHITECTURE.md`, docstrings/comments in `discovery/base.py` and `schemas.py`; tests in `test_queries_objectives.py` | DQ2 |
| DQ9 | Regression and real-provider validation | no code; the UAT harness gains a three-objective simulated journey; one manual real run by the user with DQ3 logging | DQ1–DQ8 |

DQ8 can run any time after DQ2. DQ3 is placed before DQ4 so that later real runs already produce evidence for H1/H2.

**Rollback:** every phase is self-contained and additive at the API level; the user can revert one phase with Git without breaking the contract of the others, except DQ5→DQ1/DQ4 and DQ7→DQ6, which follow their dependencies.

## 5. Tests and acceptance criteria

**Objectives (DQ1)**
- "paid internships, master's scholarships and part-time work while studying" spread over the four fields → three objectives with the right types, `compensation: paid` on the internship, `schedule: part_time` on the job;
- a hallucinated objective (quote not in the input) is dropped;
- a 10-year career aspiration is `horizon: later` and not searched;
- duplicates across fields are consolidated with both quotes kept;
- an ambiguous phrase produces a profile uncertainty, not an objective;
- no LLM objectives → the keyword fallback; neither → today's behavior;
- ids follow text order; no priority field exists.

**Queries (DQ2)**
- a job request produces no scholarship query;
- an internship request produces no degree-funding query;
- a scholarship request produces funding queries;
- the field and stated constraints appear;
- no query contains `none`/`null`;
- duplicates are removed;
- 3 objectives → at least 1 query each, 4 in total;
- 5 objectives → 4 searched, 1 recorded `not_searched`.

**Errors (DQ3)**, with a fake `urlopen`:
- 429 with `Retry-After: 2` → one retry; a successful retry counts as `ok`;
- 429 twice → the remaining queries are `skipped_rate_limited`, status `partial`;
- 400 → the next query still runs;
- 503 → one retry;
- timeout and network errors → the next query runs;
- 401 → stop, `provider_unavailable`, fallback attempted;
- slot busy and shared budget → exactly as today (existing S2 tests unchanged);
- results from successful queries are kept in every case;
- log lines contain no query text, session ID or key.

**Extraction (DQ4)**, with fixtures:
- numbered list; markdown table; `[name](url)`; citation markers; intro and closing paragraphs; header rows; no URLs; malformed URLs; duplicates across queries; valid JSON array; broken JSON → text parser.

**Selection, matching, fit (DQ5)**
- 3 objectives with candidates → each gets at least one of the 5 places;
- wrong-type exclusion (Q4):
  - a scholarship for a job-only profile is not selected, not in report entries, not in the action plan and not in the advisor's opportunity list;
  - it stays in session memory with `excluded_reason: "wrong_type"`, and `excluded_wrong_type` counts it;
  - a verified wrong type found after selection is excluded the same way;
  - the compatibility table: fellowship for a scholarship objective, research position for an internship objective, and part-time job for a job objective are **not** excluded;
  - an unknown type, an `other` objective and a profile without objectives exclude nothing;
  - a correct-type, low-fit entry is **not** excluded by this rule (Q5 governs it);
  - the advisor context has the count and no excluded names or URLs;
  - the frontend renders exactly what it renders today for the remaining entries (no new element, text or count);
  - a run where every result is wrong-type follows the Q13 decision;
- an unverified entry is never labelled verified or high-priority;
- zero fit → "weak match";
- missing eligibility stays `unknown`;
- paid/unpaid comes only from verified evidence;
- funding is `not_applicable` for a job;
- the plan has no application steps for weak entries and says so when there is no strong target.

**Persistence and advisor (DQ6, DQ7)**
- after a reload: status, `query_runs`, `fallback_used` and per-objective counts are equal to the discover response;
- they survive an R1 restore;
- report entries keep `origin: curated_source`;
- the advisor context contains `complete: false` and the failure categories after a partial run;
- the advisor prompt rule is present (the model's wording itself is checked in DQ9).

**Regression (every phase, DQ9 in full)**
- the backend suite from `backend/` (every earlier test ID collected and passing);
- `pnpm test`, `npx tsc --noEmit` and `pnpm build`;
- the contract fixtures;
- the simulated real-browser journey, extended with a three-objective profile;
- the S1 hashes; one uvicorn worker;
- the S1 Linux DNS smoke test stays a release gate (S5-2), not part of this work.

## 6. Risks

- **The model may extract objectives poorly.** Mitigation: quote validation, the keyword fallback, today's behavior as the last resort, real-profile checks in DQ9.
- **A longer analysis prompt may raise JSON repair attempts.** Measured in DQ9; the schema stays optional and additive.
- **Retry waits lengthen a discovery run by up to 20 s.** The B2 lease keeps the session alive.
- **Existing tests encode §7.3, today's templates and today's labels.** Only expectations that the approved change replaces are updated, each listed in the log; none are deleted or skipped.
- **Splitting 4 queries across several objectives gives each objective fewer results.** Raising the cap is an S2/budget decision (Q2).
- **The search model can mislabel an opportunity's type.** Exclusion at selection relies on the unverified stated type, so a correct opportunity labelled with the wrong type would be dropped. Mitigations: only an established type that matches none of the objectives excludes; unknown types pass; the compatibility table is tested; DQ9 counts exclusions on real runs. If DQ9 shows wrong exclusions, the selection-stage rule is narrowed to verified types only. That keeps the Q4 decision and costs verification places.
- **Exclusion can leave a run with no report entries.** Handled by Q13 and the existing honest states; no new UI.
- **User-visible label wording changes through data slots.** DQ5 and DQ7 end as `NEEDS_REVIEW` so the user reads the new wording.

## 7. Decisions needed before implementation

| ID | Decision | Recommendation |
|---|---|---|
| Q1 | Change the approved §7.3 selection rule (per-objective fairness, type term, mismatch last) | Approve |
| Q2 | Keep 4 queries per run and the 200,000-token search budget (S2/D6), searching at most 4 objectives per run | Keep |
| Q3 | Additive API fields (`search_signals.objectives`, candidate and report-entry fields, discovery summary fields) | Approve |
| Q4 | Wrong-type opportunities | **Decided 2026-11-08: EXCLUDE** from every user-facing recommendation (selection, report, plan, advisor list); kept internally for diagnostics only; no UI change; distinct from low fit (Q5). See 3.5 |
| Q5 | Strong-target threshold: `compatibility_score ≥ 50`, `confidence_score ≥ 40`, plus the rules in 3.5 | Approve as starting values |
| Q6 | 429 policy: one retry when `Retry-After` ≤ 10 s, at most 20 s of extra wait per run | Approve |
| Q7 | Per-query server log lines (no query text, session ID or key) | Approve |
| Q8 | Capture one real Groq search response (structure only, redacted) as a test fixture during DQ9 — uses quota | Approve |
| Q9 | No per-objective fallback in this round | Approve |
| Q10 | `registry_booster` and user-link ingestion stay unimplemented; docs corrected only | Approve |
| Q11 | Frontend logic changes limited to `api/types.ts` and `session/state.ts` (no visual change) | Approve |
| Q12 | Keyword fallback languages: English only, or English and French | English and French |
| Q13 | A run whose search worked but whose results were all excluded as wrong-type has zero report entries. Today that counts as unsuccessful: a first run shows "didn't finish", a rerun restores the earlier results. Keep that, or treat it as a completed run with no matching opportunity, shown through an existing honest state | Decide after DQ5 confirms which existing screen state a zero-entry report shows; no new UI either way |
