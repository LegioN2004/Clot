# Clot External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Latest Release:** **Clot `v0.3.1`** (`b27d13b`, **`PASS`** across all 4 platforms — `origin/agent/qa` @ `dbbb5af` §29)  
**Active Branch State:** **`agent/dev` — `v0.3.2` polish** (version alignment to `0.3.2`, `actions/checkout@v7`, `QA-048` formally accepted/ignored, docs sync)  
**Date:** 2026-12-30

---

## 1. Git Identity & Released Baselines

- **Repository:** `LegioN2004/Clot` (`agent/dev`; `agent/qa` and `main` untouched)
- **Published Release Tags (immutable):**
  - **`v0.3.1`** (Latest) → `b27d13b4857c73607539076349f080ab04f4b1f3` ([Release `v0.3.1`](https://github.com/LegioN2004/Clot/releases/tag/v0.3.1); annotated tag `62fc3bd01364a1236e5beddacbf6df3a8cecd1a8`; note its binary intentionally reports `0.3.0`, now aligned to `0.3.2` on `agent/dev`).
  - **`v0.3.0`** → `a238f7c3e486810a587d205b4ac854cb1fb6c0f2` (pre-rename baseline; [Release `v0.3.0`](https://github.com/LegioN2004/Clot/releases/tag/v0.3.0); superseded by `v0.3.1` for `QA-062`–`QA-068`).
- **Latest QA Report:** `origin/agent/qa` @ `dbbb5af` (§29 on `Clot v0.3.1` @ `b27d13b`):
  - **4-Platform CI:** [`52737074727`](https://github.com/LegioN2004/Clot/actions/runs/52737074727) (`agent/dev` `b27d13b`, **`success`**, `1m56s`) and [`52737574032`](https://github.com/LegioN2004/Clot/actions/runs/52737574032) (`v0.3.1` tag, **`success`**, `2m12s`) across `ubuntu-24.04`, `ubuntu-24.04-arm`, `macos-15` APFS, and `windows-latest` NTFS (with live Windows NTFS smoke probes for `QA-062`–`QA-066`).
  - **Native Windows `x86_64-pc-windows-msvc` (user-supplied NTFS run):** `check`/`lint`/`VM (3/3)` **`PASS`**, `blood build --release --opt 3` **`PASS`** (`2,748,928` B), `blood test` `51/77` + `phase0` `17/19` (all `26` + `2` failures allowlisted symlink `IoError (tag 1)`), `blood bench` **`PASS`** (`BLAKE3` `1,920.1 MB/s`, `SHA-256` `1,750.0 MB/s`, `XXH64` `12,353.0 MB/s`), Round 3 adversarial NTFS battery **`101 PASS, 0 FAIL, 2 BLOCKED`** (Developer Mode off), including `8.3` short path (`OLLAMA~1\blobs\short83.gguf`), spaces, Unicode/CJK, and `doctor` `11/11 ok`.
  - **Verdict:** All tracked findings `QA-001`–`QA-047` and `QA-049`–`QA-068` are **closed**; **`QA-048`** is now formally documented as **accepted/ignored** (`ADR-009`).
- **Deferred / Upstream Items (`v0.4.0+`):** Replacing `df -Pk --` / PowerShell `[System.IO.DriveInfo]` subprocesses with a native `std` API or scoped FFI ([Issue #3](https://github.com/LegioN2004/Clot/issues/3)), HTTP/TLS resumable downloads & user-facing inference benchmarking (`ADR-009`), `QA-024` CoW extent accounting (`logical_upper_bound`), Blood compiler upgrades beyond `0.0.25` (including Windows `Fs.symlink`, native `macos-x86_64` tarball, and `std.hash.Blake3` / `std.crypto.Sha256` audit status).
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees. Zero FFI; OS subprocesses are used only for disk-space queries (`df -Pk --` on Unix, PowerShell `[System.IO.DriveInfo]` on Windows per `ADR-001`).

---

## 2. `v0.3.1` Remediation Summary (`25f9119`, Verified Closed in §29)

| ID | Severity | Files | Fix |
|---|---|---|---|
| **`QA-062`** | **CRITICAL** | `src/model.blood`, `src/migrate.blood`, `tests/migrate_tests.blood` | `model.strip_win_segment_dots_spaces` applied before + after `std.path.normalize` in `with_leading_slash`. |
| **`QA-063`** | **HIGH** | `src/index.blood`, `src/discover.blood`, `src/migrate.blood`, `tests/formats_tests.blood` | `index.resolve_home_dir` (`HOME` → `USERPROFILE`), `APPDATA`/`LOCALAPPDATA`/`USERPROFILE` config/index/root fallbacks. |
| **`QA-064`** | **MEDIUM** | `src/ops.blood`, `tests/formats_tests.blood` | `canonical_dir_cmp` strips `\\?\`/`//?/` + trailing dots/spaces and ASCII-lowercases Windows drive/UNC paths (preserving POSIX case sensitivity). |
| **`QA-065`** | **MEDIUM** | `src/ops.blood`, `src/cli.blood`, `src/migrate.blood`, `tests/migrate_tests.blood` | Exported `ops.validate_non_empty_global`; enforced in `run_doctor`, `run_share`, `run_rollback`, and `run_move`. |
| **`QA-066`** | **LOW** | `src/formats.blood`, `tests/formats_tests.blood` | `is_safe_shard_rel_name` rejects trailing `.`/`' '` and case-insensitive Win32 reserved device stems (`CON`..`LPT9`). |
| **`QA-067`** | **LOW** | `src/ops.blood`, `tests/formats_tests.blood` | Matched `d.severity` (`info` / `warn` / `error`) in `format_scan_human`. |
| **`QA-068`** | **LOW / UX** | `src/cli.blood`, `README.md` | Clarified `storage --path` help text and README guidance to avoid scanning full drive/filesystem roots. |

---

## 3. Post-`v0.3.1` Polish on `agent/dev` (This Handoff)

- **Version metadata alignment (`0.3.0` → `0.3.2`):** Updated `package.blood`, `src/model.blood` (`CLOT_VERSION`), `src/cli.blood` (`@cli.Command`), and `tests/cli_e2e_tests.blood` so the next release tag matches `clot --version`.
- **CI Node.js 24 upgrade:** Bumped `actions/checkout@v4` → `actions/checkout@v7` in `.github/workflows/ci.yml` to clear Node.js 20 deprecation annotations.
- **`QA-048` formally resolved (accepted/ignored):** Documented in `src/formats.blood`, `docs/DECISIONS.md` (`ADR-009`), `docs/ROADMAP.md`, and `README.md` that Safetensors trailing binary bytes past the highest tensor `data_offsets` end are intentionally accepted/ignored (padded and sparse files), while header JSON trailing garbage remains strictly rejected.
- **Docs sync:** Updated `README.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md` to reflect shipped `v0.3.1` (`b27d13b`, QA §29 **`PASS`**) and tightened the disk-space subprocess disclaimer wording.

---

## 4. Next Planned Milestone (`v0.4.0+`)

No further manual hardware runs are needed for `v0.3.1`. Batch the next external QA pass for `v0.4.0+` (or if tagging a `v0.3.2` polish release). Open engineering candidates:
- **Issue #3:** Draft ADR to replace `df -Pk --` / PowerShell `DriveInfo` subprocesses with native Blood `std` API or scoped FFI (`statvfs` / `GetDiskFreeSpaceExW`).
- **Blood toolchain evaluation:** Upstream `anomalyco/blood` has progressed past `0.0.25`; evaluate upgrades on a dedicated branch for Win32 `Fs.symlink`, native `macos-x86_64`, and stdlib crypto audit status.
- **`ADR-009` deferred workstreams:** Resumable verified model downloads and optional user-facing inference benchmarking (each requires a dedicated ADR).
- **`QA-024` CoW extent accounting:** Upgrade `logical_upper_bound` once `std` or approved FFI exposes `st_blocks` / APFS `getattrlist` / Linux `FIEMAP`.
