# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.3.0` — Pre-Tag Reconciliation (`QA-001`–`QA-047`, `QA-049`–`QA-058` closed; `QA-048` open/deferred; `QA-059`–`QA-061` reconciled)  
**Handoff Status:** **`ready_for_QA` — `QA-059`–`QA-061` Reconciled (`origin/agent/qa` @ `a8dc9bb` §25; CI pending on this push)**  
**Date:** 2026-12-30

---

## 1. Git Identity & Reviewed Baselines

- **Repository:** `LegioN2004/ModelVault` (`agent/dev`; `agent/qa` and `main` untouched)
- **QA Sign-Offs & Audits Recorded:**
  - `v0.1.x` read-only core: `agent/dev` @ `3951b94` — Final sign-off (`origin/agent/qa` @ `2f318e5`).
  - `v0.2.0` + `v0.3.0` (`563efee`): **`PASS`** on `x86_64-unknown-linux-gnu` (§18), `aarch64-apple-darwin` APFS incl. real `EXDEV` (§19–§20), `aarch64-unknown-linux-gnu` (§20), and `x86_64-apple-darwin` Rosetta 2 (§20).
  - `v0.3.0` (`afa89c2` / `7cb68f9`, `origin/agent/qa` @ `a4c3199`, §22–§23): **`PASS`** on **`x86_64-unknown-linux-gnu`** (`77/77`, `3/3` VM, `19/19` `phase0`, `40/40` CLI) and **`PASS` (Windows Release Hold LIFTED)** on **`x86_64-pc-windows-msvc`** (`51/77` unit w/ `0` non-symlink failures, `17/19` `phase0`, `88 PASS / 0 FAIL / 2 BLOCKED` NTFS battery, `blood bench` `PASS`).
  - Pre-tag audit (`fe36b1e`, `origin/agent/qa` @ `a8dc9bb`, §24–§25): **`CONDITIONAL PASS`** — tag held pending `QA-059`–`QA-061` (reconciled in this commit atop `fe36b1e`).
- **Commits Atop `afa89c2`:**
  - `902a7f9`: cherry-picked zero-bill public-repo `.github/workflows/ci.yml` from `agent/qa` (`8a17610`).
  - `63b264d`: initialized isolated `cfg`/`state`/`models` index via `scan --path` before `doctor` and passed `--path` to `storage` in Unix CI smoke step (CI run `52696770825` all green).
  - `fe36b1e`: synced `README.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md` (CI run `52697448295` all green).
  - This commit: reconciled `QA-059` (Option A in `ADR-001` / Issue #3), `QA-060` (strict Windows Win32 symlink `ENOSYS` allowlist verifier in `.github/workflows/ci.yml`), and `QA-061` (`README.md`, `docs/ROADMAP.md`, `docs/HANDOFF.md`).
- **Tags:** None (`v0.3.0` tag held pending final QA confirmation and explicit user approval).
- **Open / Deferred Non-Blocking Items:** `QA-048` (binary trailing bytes past tensor `data_offsets`, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), `QA-024` CoW extent accounting (`logical_upper_bound`), replacing `df`/PowerShell disk-space subprocesses with native `std` API or scoped FFI (`v0.4.0+`, [Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)), Windows Developer Mode / Blood `0.0.25` `ENOSYS` symlink tests (`26` root / `2` `phase0` enforced by CI allowlist), and native Intel `x86_64-apple-darwin` `blood test` (no Blood `0.0.25` tarball).
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees. Zero FFI; OS subprocesses used only for disk-space queries (`df -Pk --` on Unix, PowerShell `[System.IO.DriveInfo]` on Windows per `ADR-001`).

---

## 2. `QA-059`–`QA-061` Reconciliation Summary

| Finding | Severity | Resolution |
|---|---|---|
| **`QA-059`** | **Policy / Medium** | **Option A approved:** updated `docs/DECISIONS.md` (`ADR-001`) to explicitly record `df -Pk --` (Unix) + `powershell.exe`/`pwsh` `[System.IO.DriveInfo]` (Windows) as the zero-FFI disk-space exception; future native `statvfs` / `GetDiskFreeSpaceExW` tracked in [Issue #3](https://github.com/LegioN2004/ModelVault/issues/3). Updated `README.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md` to state *"zero FFI; OS subprocesses used only for disk-space queries"*. |
| **`QA-060`** | **CI / Medium** | Removed `continue-on-error: true` from Windows full test step in `.github/workflows/ci.yml`; added strict PowerShell `Assert-SymlinkOnlyFailures` gating on `std.sys.IoError (tag 1)` and exact allowlist (`26` root + `2` `phase0` names from CI run `52696770825`). Any non-allowlisted test, non-`IoError (tag 1)` error, missing summary, or `phase0` load/check/lint failure fails CI immediately. |
| **`QA-061`** | **Docs / Low–Medium** | Reconciled wording across `README.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md`: **`QA-001`–`QA-047` and `QA-049`–`QA-058` closed; `QA-048` open/deferred (Low/Info)**; fixed `README.md` `ARCHITECTURE.md` description; cleaned obsolete pending `QA-023` wording in `docs/ROADMAP.md`; clarified Win32 symlink `ENOSYS` limit vs pending work. |

---

## 3. Prior 4-Platform GitHub Actions CI Verification (`63b264d` — Run `52696770825`, `fe36b1e` — Run `52697448295`)

- **Run `52696770825` (`63b264d`):** `https://github.com/LegioN2004/ModelVault/actions/runs/52696770825` (`PUBLIC` repo, `if: github.event.repository.private == false` on every job, `permissions: contents: read`, SHA-256 double-verified Blood `0.0.25`)
- **Run `52697448295` (`fe36b1e`):** `https://github.com/LegioN2004/ModelVault/actions/runs/52697448295` (completed **`success`** across all 4 platforms)

| Platform | Runner | Result | Duration (`52696770825`) | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** | `ubuntu-24.04` | **PASS** | `43s` | `load`/`check`/`lint`, `test` (`77/77`), VM (`3/3`), `phase0` (`19/19`), release `0.3.0` + isolated `scan`/`doctor`/`storage` smoke |
| **Linux `arm64`** | `ubuntu-24.04-arm` | **PASS** | `39s` | `load`/`check`/`lint`, `test` (`77/77`), VM (`3/3`), `phase0` (`19/19`), release `0.3.0` + isolated `scan`/`doctor`/`storage` smoke |
| **macOS `arm64` (APFS)** | `macos-15` | **PASS** | `1m33s` | `load`/`check`/`lint`, `test` (`77/77`), VM (`3/3`), `phase0` (`19/19`), release `0.3.0` + isolated `scan`/`doctor`/`storage` smoke |
| **Windows `x86_64`** | `windows-latest` | **PASS** | `2m16s` | `load`/`check`/`lint`, VM (`3/3`), `QA-050` (`available_bytes=157511204864` on `D:\a\_temp\mv-win-smoke`), release `0.3.0` + Windows guardrail CLI smoke battery; `51/77` root & `17/19` `phase0` (`26` + `2` symlink-only `ENOSYS` / Dev Mode off) |

*(Informational annotation only: `actions/checkout@v4` emitted a Node.js 20 deprecation notice, auto-running on Node.js 24.)*

---

## 4. Final QA Check Checklist (`agent/qa`)

- [ ] Verify new CI run for this commit passes with the strict `QA-060` Windows allowlist step enabled (no `continue-on-error: true`).
- [ ] Confirm `QA-059` (`ADR-001` Option A + Issue #3) and `QA-061` (`README.md`, `docs/ROADMAP.md`, `docs/HANDOFF.md`) are fully reconciled with zero contradictory wording.
- [ ] Sign off **`v0.3.0` release tag readiness** (tagging itself remains gated on explicit user approval).
