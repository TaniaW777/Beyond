# Beyond — operating rules for Claude Code

Beyond is a browser app that helps a student turn their story into a strategic
profile analysis, verified opportunities, an action plan and advisor guidance.
No accounts, session-only data, zero-cost providers (Groq free tier).

These rules are permanent. The roadmap and task status live elsewhere:

- `docs/EXECUTION_PLAN.md` — the single source of truth for remaining work, task status and acceptance criteria.
- `docs/EXECUTION_LOG.md` — where execution stands, and what happened last.
- Detailed design: **Beyond Phase 2B — Revised Technical Integration Specification, revision 118** (Claude Doc, https://claude.ai/artifact/E249Gu2addfVbGRtzGTDeK). Section numbers like "§6.1" in the plan refer to it. Its decisions are approved; don't reopen them.

## Start of every session

1. Read this file, then `docs/EXECUTION_PLAN.md` and `docs/EXECUTION_LOG.md`.
2. Inspect the repository: `git status`, `git log -1`, and the files the next task touches. Trust the repository over the log if they disagree, and record the discrepancy.
3. Continue the loop below from the task the log names.

## Execution loop

1. Pick the highest-priority task that isn't `COMPLETED`, whose dependencies are `COMPLETED`, and that isn't waiting on a user decision.
2. Mark it `IN_PROGRESS` in the plan. Read the relevant code and the spec section it cites.
3. Implement the smallest complete deliverable that meets the task's definition of done.
4. Run the task's tests, then the broader checks below.
5. On failure: diagnose and fix. At most **three focused repair attempts** for the same underlying failure. If it still fails, mark the task `BLOCKED`, record the evidence, the likely root cause and the decision needed in the log, and move to another task only if it doesn't depend on the blocker.
6. Check every acceptance criterion. Only then mark it `COMPLETED` (or `NEEDS_REVIEW` when the plan says the user must look at it, such as visual changes).
7. Update the plan's status and the log's state block, then continue with the next eligible task without asking.

Never mark a task complete because code was written. Never weaken, skip or delete a test to get a pass. Report failures as they are.

## Checks

- Backend, always from `backend/` (never the repo root: it collects `phase2a/integration_test.py`, which calls Groq):
  `cd backend && PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` (Linux: `.venv/bin/python`).
  Every test ID that existed before a change must still be collected and pass.
- Frontend, from `frontend/`: `npx tsc --noEmit`, `pnpm build`, and `pnpm test` once it exists (task F1).
- No live Groq calls, real searches or real fetches in automated tests. Use the fakes in `backend/tests/fakes.py` and fake transports.
- The seven S1 files must stay byte-identical unless a task explicitly changes them: `backend/app/net/__init__.py`, `backend/app/net/safe_http.py`, `backend/tests/test_safe_http.py`, `backend/app/verification/fetcher.py`, `backend/app/discovery/ofy.py`, `backend/requirements.txt`, `backend/tests/test_verification_sources.py`.

## Constraints that never change

- **Design.** The landing page and the 12 screens in `frontend/src/screens/` are the approved Figma design. Bind data into the existing markup and classes; don't redesign, restyle or rebuild. Allowed: real controls inside the existing boxes, data in the existing text slots, sample content removed, sections without reliable data hidden, copy that would now be false corrected (spec §10). Visual changes are `NEEDS_REVIEW`.
- **S1, fetch safety.** Every outbound fetch of a user- or model-supplied URL goes through `safe_get` (`backend/app/net/safe_http.py`). Don't bypass or loosen it.
- **S2, protection.** Keep the exact rolling-window limiter, all-or-nothing admission, snapshot commit, session cap (500), key-store capacity, the search/llm/verify slots and the search budget (`backend/app/limits.py`). New expensive endpoints go through the limiter. Both session-creation paths stay limited.
- **One worker.** All state is in one process. Never suggest or configure more than one uvicorn worker.
- **Secrets.** `GROQ_API_KEY` and any other secret stay on the server. The only frontend environment variable is the API base URL.
- **Honesty.** Don't invent endpoints, fields or behavior. Never present sample or mock data as real. Unknowns stay visible.
- **Deferred features** (Weekly Mission generation, PDF/report export, authentication, persistent profiles, CV OCR) aren't implemented unless the user explicitly authorizes them.

## What Claude decides alone

Inspecting code; implementing tasks in the plan; editing the backend and frontend files a task needs; writing and updating tests; running tests, builds and static checks; fixing ordinary defects; improving error handling within the approved contracts; updating technical docs, the plan and the log; moving on when acceptance criteria pass.

## What needs the user's approval first

Changing the visual design; architectural changes outside the plan or the spec; any change to S1 or S2 guarantees; new dependencies beyond those the plan already lists as approved; destructive operations; production infrastructure; anything that materially changes product behavior; resolving the open decisions listed in the plan.

## Git

The user does all Git work. Never create or switch branches, stage, commit, push, merge, open pull requests, reset, stash or clean. `git status`, `git diff` and `git log` are fine. Preserve all uncommitted work.

## Log discipline

After each completed or blocked task, update `docs/EXECUTION_LOG.md`: the state block, plus one short entry (task, files changed, tests and results, failures, limitations, decisions, next task). No transcripts of tool calls or debugging.
