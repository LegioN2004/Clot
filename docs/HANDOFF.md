# Clot External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** Clot `v0.3.0` Shipped + Repository/Codebase Rename (`10b4991`; `QA-001`–`QA-047`, `QA-049`–`QA-061` closed; `QA-048` open/deferred)  
**Handoff Status:** **`v0.3.0` Signed Off & Tagged (`a238f7c`) | `Clot` Rename (`10b4991`) CI Green (`52727207209`)**  
**Date:** 2026-12-30

---

## 1. Git Identity & Reviewed Baselines

- **Repository:** `LegioN2004/Clot` (`agent/dev`; `agent/qa` and `main` untouched)
- **Published Release Tag:** **`v0.3.0`** → `a238f7c3e486810a587d205b4ac854cb1fb6c0f2` (immutable pre-rename release tag; [Release `v0.3.0`](https://github.com/LegioN2004/Clot/releases/tag/v0.3.0); tag CI [run `52716552771`](https://github.com/LegioN2004/Clot/actions/runs/52716552771) `success`).
- **QA Sign-Offs Recorded:**
  - `v0.1.x` read-only core: `3951b94` — Final sign-off (`origin/agent/qa` @ `2f318e5`).
  - `v0.2.0` + `v0.3.0` (`563efee`): **`PASS`** on Linux `x86_64`, macOS `arm64` APFS (incl. real `EXDEV`), Linux `arm64`, and Rosetta 2 (§18–§20).
  - `v0.3.0` (`afa89c2` / `7cb68f9`, `origin/agent/qa` @ `a4c3199`, §22–§23): **`PASS`** on Linux `x86_64` and **`PASS` (Windows Release Hold LIFTED)** on Windows `x86_64` NTFS.
  - Final `v0.3.0` sign-off (`a238f7c`, `origin/agent/qa` @ `94bb0fc`, §26): **`PASS` — Approved to Tag `v0.3.0`** (`QA-059`–`QA-061` verified closed; CI [run `52699703921`](https://github.com/LegioN2004/Clot/actions/runs/52699703921) all green).
- **Post-Tag Commits on `agent/dev`:**
  - **`10b4991`:** Full clean-cutover rename (`ModelVault` → `Clot`, `modelvault` → `clot`, `MODELVAULT_*` → `CLOT_*`, `ModelVaultError` → `ClotError`, `~/.config/clot` & `~/.local/state/clot`, `.clot-*` staging suffixes, `clot-p0`, CI `clot.tests.*` allowlist, plus `README.md:5` polish; `35` files, `+2385/-2385`, `0` leftovers; CI [run `52727207209`](https://github.com/LegioN2004/Clot/actions/runs/52727207209) all green).
  - Docs refresh updating `README.md` (quirky intro + `share`/`rollback`/`move` CLI reference + current status), `docs/ROADMAP.md`, and `docs/HANDOFF.md`.
- **Open / Deferred Non-Blocking Items:** `QA-048` (binary trailing bytes past tensor `data_offsets`, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), `QA-024` CoW extent accounting (`logical_upper_bound`), replacing `df`/PowerShell disk-space subprocesses with native `std` API or scoped FFI (`v0.4.0+`, [Issue #3](https://github.com/LegioN2004/Clot/issues/3)), Windows Developer Mode / Blood `0.0.25` `ENOSYS` symlink tests (`26` root / `2` `phase0` enforced by CI allowlist), and native Intel `x86_64-apple-darwin` `blood test` (no Blood `0.0.25` tarball).
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees. Zero FFI; OS subprocesses used only for disk-space queries (`df -Pk --` on Unix, PowerShell `[System.IO.DriveInfo]` on Windows per `ADR-001`).

---

## 2. 4-Platform GitHub Actions CI Verification (`10b4991` — Run `52727207209`)

- **Run `52727207209` (`10b4991`, `Clot` rename):** `https://github.com/LegioN2004/Clot/actions/runs/52727207209` (`PUBLIC` repo, `if: github.event.repository.private == false` on every job, `permissions: contents: read`, SHA-256 double-verified Blood `0.0.25`, strict Windows `clot.tests.*` allowlist)
- **Prior `v0.3.0` Runs:** [Run `52699703921`](https://github.com/LegioN2004/Clot/actions/runs/52699703921) (`agent/dev` @ `a238f7c`) and [Run `52716552771`](https://github.com/LegioN2004/Clot/actions/runs/52716552771) (`v0.3.0` tag @ `a238f7c`) — both **`success`**.

| Platform | Runner | Result (`52727207209`) | Duration | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** | `ubuntu-24.04` | **PASS** | `38s` | `load`/`check`/`lint`, `test` (`77/77`), VM (`3/3`), `phase0` (`19/19`), release `target/clot` (`0.3.0`) + isolated smoke |
| **Linux `arm64`** | `ubuntu-24.04-arm` | **PASS** | `56s` | `load`/`check`/`lint`, `test` (`77/77`), VM (`3/3`), `phase0` (`19/19`), release `target/clot` (`0.3.0`) + isolated smoke |
| **macOS `arm64` (APFS)** | `macos-15` | **PASS** | `1m42s` | `load`/`check`/`lint`, `test` (`77/77`), VM (`3/3`), `phase0` (`19/19`), release `target/clot` (`0.3.0`) + isolated smoke |
| **Windows `x86_64`** | `windows-latest` | **PASS** | `2m5s` | `load`/`check`/`lint`, VM (`3/3`), `QA-050`, release `target/clot.exe` (`0.3.0`) + CLI smoke battery; strict `clot.tests.*` allowlist (`51/77` + `26` symlink `ENOSYS`, `17/19` `phase0` + `2` symlink `ENOSYS`) |

*(Informational annotation only: `actions/checkout@v4` emitted a Node.js 20 deprecation notice, auto-running on Node.js 24.)*

---

## 3. Optional Next QA / Release Checklist

- [ ] Optional: quick QA smoke check of `10b4991` (renamed `Clot` CLI, env vars `CLOT_CONFIG`/`CLOT_INDEX`, paths `~/.config/clot` & `~/.local/state/clot`, `.clot-*` staging suffixes) before tagging `v0.3.1` / `v0.4.0`.
- [ ] Next feature milestone (`v0.4.0+`): evaluate [Issue #3](https://github.com/LegioN2004/Clot/issues/3) (native `statvfs` / `GetDiskFreeSpaceExW`), `QA-048`, and `ADR-009` deferred items.
