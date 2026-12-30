# Clot External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Latest Release:** **Clot `v0.3.2`** (`f33d291`, **`PASS`** across all 4 platforms — `origin/agent/qa` @ `65fcaea` §30)  
**Active Branch State:** **`agent/dev` — `v0.4.0` planning** (`ADR-010` **Proposed** for [Issue #3](https://github.com/LegioN2004/Clot/issues/3); awaiting approval before any FFI/`package.blood` edits)  
**Date:** 2026-12-30

---

## 1. Git Identity & Released Baselines

- **Repository:** `LegioN2004/Clot` (`agent/dev`; `agent/qa` and `main` untouched)
- **Published Release Tags (immutable):**
  - **`v0.3.2`** (Latest) → `f33d29110f2677e721d0a46986aa1c93d6441af7` ([Release `v0.3.2`](https://github.com/LegioN2004/Clot/releases/tag/v0.3.2); `clot --version` → `0.3.2`, `actions/checkout@v7`, `QA-048` resolved accepted/ignored).
  - **`v0.3.1`** → `b27d13b4857c73607539076349f080ab04f4b1f3` ([Release `v0.3.1`](https://github.com/LegioN2004/Clot/releases/tag/v0.3.1); native Windows NTFS `101 PASS / 0 FAIL / 2 BLOCKED`).
  - **`v0.3.0`** → `a238f7c3e486810a587d205b4ac854cb1fb6c0f2` (pre-rename baseline; [Release `v0.3.0`](https://github.com/LegioN2004/Clot/releases/tag/v0.3.0); superseded by `v0.3.1`/`v0.3.2`).
- **Latest QA Report:** `origin/agent/qa` @ `65fcaea` (§30 on `f33d291`):
  - **4-Platform CI:** [`52785099378`](https://github.com/LegioN2004/Clot/actions/runs/52785099378) (`agent/dev` `f33d291`, **`success`**, `2m16s`: `ubuntu-24.04` `43s`, `ubuntu-24.04-arm` `39s`, `macos-15` `1m19s`, `windows-latest` `2m11s`; zero Node.js 20 deprecation warnings).
  - **Verdict:** **`PASS`** — `QA-001`–`QA-047` and `QA-049`–`QA-068` **verified fixed**; **`QA-048`** formally resolved (**accepted/ignored** per `ADR-009`). Manual hardware check: `SKIP` (no runtime changes since `v0.3.1` §29 NTFS `PASS`).
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees. Currently zero FFI; OS subprocesses are used only for disk-space queries (`df -Pk --` on Unix, PowerShell `[System.IO.DriveInfo]` on Windows per `ADR-001`; replacement evaluated in proposed `ADR-010`).

---

## 2. `v0.3.1`–`v0.3.2` Closed Summary

| ID | Severity | Resolution |
|---|---|---|
| **`QA-062`–`QA-068`** | CRITICAL–LOW | Fixed in `25f9119`, verified in QA §28–§29 (`v0.3.1`). |
| **`QA-048`** | Low / Info | Formally resolved as accepted/ignored in `f33d291` (`src/formats.blood:821-823`, `ADR-009`), verified in QA §30 (`v0.3.2`). |
| **`0.3.2` polish** | Hygiene | Version metadata aligned (`0.3.2`), `actions/checkout@v7` (`node24`), docs synced (`f33d291`, QA §30 **`PASS`**). |

---

## 3. Active `v0.4.0+` Design Work (`agent/dev`)

- **`ADR-010` (`Proposed`, [docs/DECISIONS.md](DECISIONS.md)):** Evaluates [Issue #3](https://github.com/LegioN2004/Clot/issues/3) — confirms Blood `v0.0.26`–`v0.0.28` still lacks native disk-space APIs and `std.sys.Process` is used exclusively by `StorageInfo.Host`. Recommends Option C (single-symbol C11 shim `native/clot_fs_space.c` wrapping `statvfs` / `GetDiskFreeSpaceExW`, compiled via `Ffi.common.c_sources`, **dropping `.Process`** from `package.blood` `caps`). **No code or manifest changes made yet** — awaits explicit approval.
- **Other Deferred Workstreams:**
  - Blood compiler upgrades beyond `0.0.25` (upstream `v0.0.28` adds `Ffi.archives`, `std.ffi` origin checks, `std.cli.report` exit `1`, stricter `banned_knob_name` lint — evaluate on a separate spike branch).
  - `ADR-009` resumable verified HTTP/TLS downloads and optional user-facing inference benchmarking (each requires a dedicated ADR).
  - `QA-024` CoW extent accounting (`logical_upper_bound`).
  - Win32 `Fs.symlink` `ENOSYS` / Developer Mode (`26` root + `2` `phase0` CI allowlist) and native Intel `x86_64-apple-darwin` `blood test`.
