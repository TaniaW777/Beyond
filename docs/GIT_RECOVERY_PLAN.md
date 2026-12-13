# Beyond — Git Recovery & Synchronization Plan (M2.5)

**Updated:** 2026-12-13  
**Rule:** The repository owner personally executes **every** Git write operation (`fetch`, `switch`, `add`, `commit`, `push`, `merge`, `rebase`, PR merge). Preparation scripts are **strictly read-only** against Git state (`git add`/`commit`/`push`/`switch`/`reset`/`clean`/`fetch`/`rebase`/`merge` are blocked by allowlist in Part A).

---

## 1. Verified Local Repository Baseline

- **Current branch (`HEAD`):** `feat/screen-13-recover-and-continue` at `9d8375cd8786e7f93262995bcdb805cbfe66b162` (`Merge pull request #19` ancestor).
- **Remote (`origin`):** `https://github.com/TaniaW777/Beyond.git`
- **Cached `origin/main`:** `3cbbe07b8b95a68c38b87f57b856a8029ecf44c0` (`2026-11-07`).
- **Local `main`:** `5b35277520ae2007f87524dbc373370b188cd987` (`behind 33`; do **not** check out while uncommitted work exists).
- **Working tree (`git status --porcelain=v1 -uall -z`):** **161** uncommitted entries (`56 M`, `105 ??`, `0` staged, `0` deleted, `0` renamed).
  - **160** entries scheduled across `C1–C39` (`55 M, 105 ??`).
  - **1** protected entry **excluded by default** (remains local-only & unpublished unless explicitly authorized): `backend/requirements.txt` (`M`).

---

## 2. Seven Protected S1 Files & SHA-256 Baselines

All 7 must match their approved SHA-256 baselines before backup, before/after branch switch, before/after every milestone commit, and before every push. `C3` stages only the 6 non-requirements S1 files; `backend/requirements.txt` remains excluded and unstaged:

1. `backend/app/net/__init__.py` (`??`) — `E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855`
2. `backend/app/net/safe_http.py` (`??`) — `F58ED18A114B21F369EBA7820AA76F8D98D2E37F0D58A3535B00CBFA99B3203C`
3. `backend/tests/test_safe_http.py` (`??`) — `4DD74970A8591B388206F208496E8CB5266EF46BF7065EBB13B38D3A15AAAA23`
4. `backend/app/verification/fetcher.py` (`M`) — `AE155D2C128EEA7DCBEF96C02BA8F290C13BB9898270FDB87ABEC878C6805A3C`
5. `backend/app/discovery/ofy.py` (`M`) — `AAD11CC1B93433D4FCBB99F8C312BCC00FABF80B24C9FAC48DD660E5FA6CB195`
6. `backend/requirements.txt` (`M`, **EXCLUDED**) — `138BB251B0E65AC335B6627C83A30FC7EEA58C6C9602FAF2741974FF3A4EE7AF`
7. `backend/tests/test_verification_sources.py` (`M`) — `2E34D62E5D3835ABB6119C8E3BFA995098C299135A0A3743B73DD4E05E9913EF`

*(Note: While `backend/requirements.txt` stays excluded, `C1–C39` is code-publication ready, NOT fresh-machine installation ready, because `dnspython==2.9.2` is not pinned on GitHub until `backend/requirements.txt` is explicitly published. Linux S1 DNS verification `S5-2` and `--workers 1` S2 deployment remain mandatory release gates.)*

---

## 3. Six-Push Publication Structure (`39` Commits, `160` Published Files)

| Push | Commits | # Commits | Files Published | Cumulative | Key Verification Gate |
|---|---|---:|---:|---:|---|
| **Push 1** | `C1–C6` | 6 | `15` (`7 M, 8 ??`) | `15 / 160` | `pip check`, `py_compile`, Push 1 `pytest` (with `conftest.py`) |
| **Push 2** | `C7–C15` | 9 | `34` (`22 M, 12 ??`) | `49 / 160` | `py_compile`, Push 2 unit + `test_api.py` `pytest` |
| **Push 3** | `C16–C22` | 7 | `40` (`6 M, 34 ??`) | `89 / 160` | Full backend `pytest` + 5x `test_advisor_concurrency.py` |
| **Push 4** | `C23–C27` | 5 | `26` (`7 M, 19 ??`) | `115 / 160` | `tsc --noEmit`, `pnpm test`, `vite build` |
| **Push 5** | `C28–C38` | 11 | `35` (`11 M, 24 ??`) | `150 / 160` | `tsc --noEmit`, `pnpm test`, `vite build`, frontend hygiene scan |
| **Push 6** | `C39` | 1 | `10` (`2 M, 8 ??`) | **`160 / 160`** | Doc hygiene scan, full backend `pytest`, `tsc`, `pnpm test`, `vite build` |

- **Per-commit inventory (`C1–C39`):** Stored machine-verifiably in `_inventory.ps1` (Part A script bundle in conversation scratch `m25_scripts/`) and listed verbatim in the M2.5 Manual Execution Guide.
- **Branch & Recovery Rule:** Run Part A script `00-backup-and-manifest.ps1` first, then `01-sync-and-branch-check.ps1 -Phase PreSwitch`, execute manual `git fetch origin --prune` and `git switch -c release/phase2b-integration origin/main` only if live `origin/main` equals `3cbbe07` with 0 path/prefix collisions, verify via `01-sync-and-branch-check.ps1 -Phase PostSwitch`, and run `02`–`07` (`-Phase PreCommit` → manual commits → `-Phase PrePush` tests → manual push → `-Phase PostPush` check). On any unexpected failure, **stop** and inspect the timestamped diagnostic report in `logs/` before deciding any recovery action.
