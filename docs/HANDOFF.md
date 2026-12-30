# Clot External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** Clot `v0.3.1` Candidate — `QA-062`–`QA-068` Post-Rename Remediation (code @ `25f9119`; `QA-048` open/deferred)  
**Handoff Status:** **`ready_for_QA` — `QA-062`–`QA-068` Remediated on Linux `x86_64` (`origin/agent/qa` @ `6b90d48` §27)**  
**Date:** 2026-12-30

---

## 1. Git Identity & Reviewed Baselines

- **Repository:** `LegioN2004/Clot` (`agent/dev`; `agent/qa` and `main` untouched)
- **Published Release Tag:** **`v0.3.0`** → `a238f7c3e486810a587d205b4ac854cb1fb6c0f2` (immutable pre-rename release tag; [Release `v0.3.0`](https://github.com/LegioN2004/Clot/releases/tag/v0.3.0); note §27 findings `QA-062`–`QA-068` also affect `v0.3.0`).
- **Latest QA Report:** `origin/agent/qa` @ `6b90d48` (§27 on `eb31dc7` / `10b4991`):
  - **`aarch64-apple-darwin` (APFS, dual DMG):** **`PASS`** (`77/77`, `3/3`, `19/19`).
  - **`aarch64-unknown-linux-gnu` (OrbStack):** **`PASS`** (`77/77`, `3/3`, `19/19`).
  - **`x86_64-apple-darwin` (Rosetta 2):** **`PASS (Rosetta 2)`** (`15/15` parity).
  - **`x86_64-pc-windows-msvc` (NTFS):** **`FAIL`** — `QA-062` (CRITICAL NTFS trailing-dot/space bypass) + `QA-063`–`QA-068` (prior `QA-049`–`QA-058` confirmed closed).
- **Remediation Commit:** **`25f9119`** (`fix(windows,cli): remediate QA-062..QA-068 post-rename findings`, `9` files, `+188/-31`), plus this docs sync. Version string stays `0.3.0` pending explicit `v0.3.1` bump/tag approval.
- **Open / Deferred Non-Blocking Items:** `QA-048` (binary trailing bytes past tensor `data_offsets`, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), `QA-024` CoW extent accounting (`logical_upper_bound`), replacing `df`/PowerShell disk-space subprocesses with native `std` API or scoped FFI (`v0.4.0+`, [Issue #3](https://github.com/LegioN2004/Clot/issues/3)), Windows Developer Mode / Blood `0.0.25` `ENOSYS` symlink tests (`26` root / `2` `phase0` enforced by CI allowlist), and native Intel `x86_64-apple-darwin` `blood test`.
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees. Zero FFI; OS subprocesses used only for disk-space queries (`df -Pk --` on Unix, PowerShell `[System.IO.DriveInfo]` on Windows per `ADR-001`).

---

## 2. `QA-062`–`QA-068` Remediation Summary (`25f9119`)

| ID | Severity | Files | Fix |
|---|---|---|---|
| **`QA-062`** | **CRITICAL** | `src/model.blood`, `src/migrate.blood`, `tests/migrate_tests.blood` | Added `model.strip_win_segment_dots_spaces` (strips trailing ASCII `.` and `' '` per `/` segment while preserving `.`, `..`, and all-dot/space segments) and applied before + after `std.path.normalize` in `with_leading_slash`. |
| **`QA-063`** | **HIGH** | `src/index.blood`, `src/discover.blood`, `src/migrate.blood`, `tests/formats_tests.blood` | Added `index.resolve_home_dir` (`HOME` → `USERPROFILE`), `APPDATA` / `USERPROFILE` config fallbacks, `LOCALAPPDATA` / `USERPROFILE` index fallbacks, and `USERPROFILE` fallback in `discover.resolve_roots` and `migrate.collect_ollama_root_prefixes`. |
| **`QA-064`** | **MEDIUM** | `src/ops.blood`, `tests/formats_tests.blood` | Updated `canonical_dir_cmp` to strip `\\?\` / `//?/` prefixes, strip trailing dots/spaces per segment, and ASCII-lowercase full Windows drive and UNC paths (preserving POSIX case sensitivity). |
| **`QA-065`** | **MEDIUM** | `src/ops.blood`, `src/cli.blood`, `src/migrate.blood`, `tests/migrate_tests.blood` | Exported `ops.validate_non_empty_global`; enforced it in `run_doctor` (now `fails { ClotError }`), `run_share`, `run_rollback`, and `run_move`. |
| **`QA-066`** | **LOW** | `src/formats.blood`, `tests/formats_tests.blood` | Updated `is_safe_shard_rel_name` to reject trailing `.`/`' '` and case-insensitive Win32 reserved device stems (`CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`, including trailing spaces before `.`). |
| **`QA-067`** | **LOW** | `src/ops.blood`, `tests/formats_tests.blood` | Matched `d.severity` (`info` / `warn` / `error`) in `format_scan_human` instead of hardcoding `warn`. |
| **`QA-068`** | **LOW / UX** | `src/cli.blood`, `README.md` | Clarified `storage --path` help text and README guidance to avoid scanning full drive/filesystem roots (`/` or `C:\`). |

---

## 3. Verification Gates (`x86_64-unknown-linux-gnu`, `blood 0.0.25 #e480e909`)

```sh
export PATH="$HOME/.local/blood:$PATH"
blood check                                                          # PASS: ok: check
blood lint                                                           # PASS: exit 0 (0 errors, 0 warnings, 0 new advice; 7 pre-existing src/ advice items)
blood test --timeout 120                                             # PASS: 77/77 (executed=68 cached=9 failed=0 skipped=0 refused=0)
blood test --engine vm -k "(VM)"                                     # PASS: 3/3 (cases=8 each)
(cd phase0 && blood load . && blood check && blood lint && blood test) # PASS: 19/19 (executed=16 cached=3, 0 lint findings)
blood build clot.main --release --opt 3 -o target/clot               # PASS: ok: built clot.main.main -> target/clot
```

**Live CLI Probes (`./target/clot` @ `25f9119`):**
- `QA-062` (`4/4` `rc=1`, `refused unsafe operation`): `C:\ollama_root\blobs.\tdot.gguf`, `C:\ollama_root\Manifests .\tdot`, `C:\ollama_root\blobs \tspace.gguf`, `\\?\C:\ollama_root\manifests-v3.\x.gguf`.
- `QA-065` (`4/4` `rc=1`, `clot: invalid config: --index must not be empty`): `clot -i "" doctor`, `share`, `rollback tx1`, `move a b`.

---

## 4. Re-Verification Checklist (`agent/qa`)

- [ ] **`QA-062` (Windows NTFS):** Confirm `move --apply --force` and `share` refuse `blobs.`, `Manifests .`, `blobs `, and `\\?\C:\...\manifests-v3.\` without creating files inside the managed root.
- [ ] **`QA-063` (Windows):** Confirm stock Windows (`HOME`/`XDG_*` unset, `USERPROFILE`/`APPDATA`/`LOCALAPPDATA` set) resolves config/index under `%APPDATA%`/`%LOCALAPPDATA%` (or `%USERPROFILE%` fallback) and includes `%USERPROFILE%\.ollama\models`.
- [ ] **`QA-064` (Windows):** Confirm `config add-dir` deduplicates `C:\dedup_dir`, `\\?\C:\dedup_dir`, and `C:\DEDUP_DIR` to `1` entry (while `/Posix/Dir` and `/posix/dir` stay distinct on Unix).
- [ ] **`QA-065` (All):** Confirm `clot -i ""` / `-c ""` fails `rc=1` `InvalidConfig` on `doctor`, `share`, `rollback`, and `move`.
- [ ] **`QA-066` / `QA-067` / `QA-068` (Windows + Unix):** Confirm `model.safetensors.`, `CON.safetensors`, `nul`, `LPT9.index`, and `COM1 .safetensors` fail `SafetyRefused`; `format_scan_human` emits `[info:unreferenced_ollama_blob]`; `storage --help` warns against drive/filesystem roots.
- [ ] Confirm 4-platform GitHub Actions CI run for this push passes green (`ubuntu-24.04`, `ubuntu-24.04-arm`, `macos-15`, `windows-latest`), then advise on bumping/tagging **`v0.3.1`** (requires explicit user approval).
