# Beyond — Git Recovery & Synchronization Plan (M2.5)

**Updated:** 2026-12-13  
**Execution status:** **COMPLETED (`2026-12-13`)** under one-time user authorization (revoked upon M2.5 completion; user resumes sole Git control for M3+). All `39` commits (`C1–C39`) and `160` files are published across `6` sequential pushes on `origin/release/phase2b-integration` (`b4a2f77e415f4b166d87d1b5ae35bdbe9d1d55eb`). `backend/requirements.txt` remains local-only and excluded (`SHA-256 138BB251B0E65AC335B6627C83A30FC7EEA58C6C9602FAF2741974FF3A4EE7AF`).  
**Rule:** The repository owner personally executes Git write operations for M3 and beyond.

---

## 1. Published & Local Repository State (Post-M2.5)

- **Active branch (`HEAD`):** `release/phase2b-integration` at `b4a2f77e415f4b166d87d1b5ae35bdbe9d1d55eb` (`39` commits `b7132e3`..`b4a2f77` above `origin/main` `3cbbe07b8b95a68c38b87f57b856a8029ecf44c0`).
- **Remote (`origin`):** `https://github.com/TaniaW777/Beyond.git` (`origin/release/phase2b-integration` verified `== b4a2f77e415f4b166d87d1b5ae35bdbe9d1d55eb`; `main` untouched at `3cbbe07`).
- **Previous working branch:** `feat/screen-13-recover-and-continue` remains locally at `9d8375cd8786e7f93262995bcdb805cbfe66b162`; local `main` remains at `5b35277520ae2007f87524dbc373370b188cd987`.
- **Backup verified:** `beyond-m25-backup-20261213-154340` (`git-history.bundle` verified with 36 refs; `161/161` copied files SHA-256 verified with `0` mismatches).
- **Working tree after Push 6 (`C39`):** Contained ONLY protected local-only ` M backend/requirements.txt`. Subsequent M2.5 closeout doc updates (`docs/GIT_RECOVERY_PLAN.md`, `docs/PROJECT_STATUS.md`, `docs/EXECUTION_LOG.md`) are intentionally left unstaged/local-only so M3 begins cleanly under user Git ownership without exceeding the 39-commit M2.5 authorization.
  - **160** files published across `C1–C39` (`55 M, 105 ??`).
  - **1** protected entry **excluded** (local-only & unpublished unless explicitly authorized): `backend/requirements.txt` (`M`).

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

## 3. Executed Six-Push Publication Record (`39` Commits, `160` Published Files)

| Push | Commits | # Commits | Files Published | Verified Remote Tip SHA | Key Verification Gate Results |
|---|---|---:|---:|---|---|
| **Push 1** | `C1–C6` | 6 | `15` (`7 M, 8 ??`) | `62fe579e61b02b7c12b5bea384634ae9cf4c44e9` | `pip check` exit 0, `py_compile` exit 0, `pytest-push1`: `174 passed, 0 failed, 0 skipped` |
| **Push 2** | `C7–C15` | 9 | `34` (`22 M, 12 ??`) | `c86438faa2ae4d07c50013f4bac05777c642ae1c` | `py_compile` exit 0, `pytest-push2`: `391 passed, 0 failed, 0 skipped` |
| **Push 3** | `C16–C22` | 7 | `40` (`6 M, 34 ??`) | `b335d773b1fbe6ba4ccfb45d2c84b2032c95f949` | `pytest-full`: `973 passed, 0 failed, 0 skipped`; `5/5` concurrency runs passed |
| **Push 4** | `C23–C27` | 5 | `26` (`7 M, 19 ??`) | `320fdd362583ffe3bf297262ad722aeb515b377e` | `tsc` exit 0, `vitest-push4`: `12 files / 224 tests passed`, `vite build` exit 0 |
| **Push 5** | `C28–C38` | 11 | `35` (`11 M, 24 ??`) | `48382db6209b20aa3ce41ba45ec439c338f3b558` | `tsc` exit 0, `vitest-full`: `224 passed`, `vite build` exit 0, hygiene scan `0/197` (4 `.woff2` via LFS) |
| **Push 6** | `C39` | 1 | `10` (`2 M, 8 ??`) | **`b4a2f77e415f4b166d87d1b5ae35bdbe9d1d55eb`** | Doc hygiene scan clean, `pytest-final`: `973 passed`, `tsc` exit 0, `vitest-final`: `224 passed`, `vite build` exit 0 |

- **Per-commit inventory (`C1–C39`):** Stored machine-verifiably in `_inventory.ps1` (conversation scratch `m25_scripts/`).
- **Remaining open gates after Push 6:** (1) `backend/requirements.txt` remains local-only/unpublished unless authorized; (2) PR/merge of `release/phase2b-integration` into `main` awaits user review; (3) Linux S1 DNS smoke test (`S5-2`), M3 P1 fixes, `S4-6` visual confirmation, live Groq `DQ9`, and single-worker hosting (`S5-3`–`S5-5`) remain open.
